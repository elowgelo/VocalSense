import csv
import ctypes
import io
import json
import math
import os
import time
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from config import DATABASE_URL
from database import get_db
from dsp import analyze_audio_signal, decode_audio_bytes
from models import (
    User,
    VocalProfile,
    Report,
    FinancialTransaction,
    GlobalSystemConfig,
    AuditLog,
    RefreshToken,
)
from schemas import UserTierUpdateIn, UserSuspendUpdateIn, GlobalConfigUpdateIn
from security import require_superadmin

router = APIRouter(tags=["Admin Console Suite"])

_MONTH_ID = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agt",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}

_SPECTRUM_LABELS = [
    "60Hz", "75Hz", "90Hz", "110Hz", "125Hz", "150Hz",
    "180Hz", "215Hz", "250Hz", "300Hz", "350Hz", "420Hz",
    "500Hz", "620Hz", "750Hz", "900Hz", "1kHz", "1.5kHz",
    "2kHz", "3kHz", "4kHz", "6kHz", "10kHz", "16kHz",
]

_PREV_CPU_TIMES: Optional[Tuple[int, int, int]] = None


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_rupiah(val: float) -> str:
    return f"Rp {int(round(val or 0)):,}".replace(",", ".")


def _format_compact_rupiah(val: float) -> str:
    v = float(val or 0)
    if v >= 1_000_000:
        return f"Rp {v / 1_000_000:.2f}M"
    if v >= 1_000:
        return f"Rp {int(round(v / 1_000))}rb"
    return _format_rupiah(v)


def _format_id_date(dt: Optional[datetime]) -> str:
    d = _ensure_utc(dt)
    if not d:
        return "-"
    return f"{d.day:02d} {_MONTH_ID.get(d.month, 'Jan')} {d.year}"


def _format_id_short(dt: Optional[datetime]) -> str:
    d = _ensure_utc(dt)
    if not d:
        return "-"
    return f"{d.day:02d} {_MONTH_ID.get(d.month, 'Jan')}"


def _format_relative_time(dt: Optional[datetime], now: datetime) -> str:
    d = _ensure_utc(dt)
    if not d:
        return "-"
    diff = max(0, int((now - d).total_seconds()))
    if diff < 60:
        return f"{diff}d lalu"
    if diff < 3600:
        return f"{diff // 60}m lalu"
    if diff < 86400:
        return f"{diff // 3600}j lalu"
    return f"{diff // 86400}h lalu"


def _plan_human_label(plan_id: Optional[str]) -> str:
    mapping = {
        "pro_monthly": "Pro Vokal Bulanan",
        "pro_yearly": "Pro Vokal Tahunan",
        "premium_monthly": "Premium Konservatori (Bulanan)",
        "premium_yearly": "Premium Konservatori (Tahunan)",
    }
    return mapping.get((plan_id or "").lower(), plan_id or "Langganan VocalSense")


def _tier_human_label(tier: Optional[str]) -> str:
    t = (tier or "free").lower()
    if t == "pro":
        return "Pro Vokal"
    if t == "premium":
        return "Premium"
    return "Free"


def _db_engine_label() -> str:
    url = (DATABASE_URL or "").lower()
    if "postgres" in url:
        return "PostgreSQL"
    return "SQLite"


def _get_host_memory_gb() -> Tuple[float, float, float]:
    """Measure real host OS physical memory (used_gb, total_gb, pct)."""
    # 1. Windows GlobalMemoryStatusEx
    if os.name == "nt":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                total_gb = stat.ullTotalPhys / (1024 ** 3)
                avail_gb = stat.ullAvailPhys / (1024 ** 3)
                used_gb = max(0.0, total_gb - avail_gb)
                pct = (used_gb / total_gb * 100.0) if total_gb > 0 else float(stat.dwMemoryLoad)
                return (round(used_gb, 1), round(total_gb, 1), round(pct, 1))
        except Exception:
            pass

    # 2. Linux /proc/meminfo
    if os.path.exists("/proc/meminfo"):
        try:
            mem = {}
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.split(":")
                    if len(parts) == 2:
                        val_kb = int(parts[1].strip().split()[0])
                        mem[parts[0].strip()] = val_kb
            total_kb = mem.get("MemTotal", 0)
            avail_kb = mem.get("MemAvailable", mem.get("MemFree", 0))
            if total_kb > 0:
                used_kb = max(0, total_kb - avail_kb)
                return (
                    round(used_kb / (1024 ** 2), 1),
                    round(total_kb / (1024 ** 2), 1),
                    round(used_kb / total_kb * 100.0, 1),
                )
        except Exception:
            pass

    return (0.0, 0.0, 0.0)


def _read_os_cpu_ticks() -> Optional[Tuple[int, int, int]]:
    """Return (idle_ticks, kernel_ticks, user_ticks) from OS."""
    if os.name == "nt":
        try:
            class FILETIME(ctypes.Structure):
                _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]

            idle_ft, kernel_ft, user_ft = FILETIME(), FILETIME(), FILETIME()
            if ctypes.windll.kernel32.GetSystemTimes(
                ctypes.byref(idle_ft), ctypes.byref(kernel_ft), ctypes.byref(user_ft)
            ):
                idle = (idle_ft.dwHighDateTime << 32) | idle_ft.dwLowDateTime
                kernel = (kernel_ft.dwHighDateTime << 32) | kernel_ft.dwLowDateTime
                user = (user_ft.dwHighDateTime << 32) | user_ft.dwLowDateTime
                return (idle, kernel, user)
        except Exception:
            return None

    if os.path.exists("/proc/stat"):
        try:
            with open("/proc/stat", "r", encoding="utf-8") as f:
                first = f.readline().split()
            if first and first[0] == "cpu":
                vals = [int(x) for x in first[1:8]]
                idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
                total = sum(vals)
                return (idle, total - idle, 0)
        except Exception:
            return None
    return None


def _get_host_cpu_pct() -> float:
    """Measure real host OS CPU utilization % across idle/kernel/user ticks."""
    global _PREV_CPU_TIMES
    cur = _read_os_cpu_ticks()
    if cur is None:
        return 0.0

    if _PREV_CPU_TIMES is None:
        _PREV_CPU_TIMES = cur
        time.sleep(0.05)
        cur2 = _read_os_cpu_ticks()
        if cur2 is None:
            return 0.0
        prev = _PREV_CPU_TIMES
        _PREV_CPU_TIMES = cur2
        cur = cur2
    else:
        prev = _PREV_CPU_TIMES
        _PREV_CPU_TIMES = cur

    idle_delta = cur[0] - prev[0]
    total_delta = (cur[1] + cur[2]) - (prev[1] + prev[2])
    if os.name != "nt":
        total_delta += idle_delta
    if total_delta <= 0:
        return 0.0
    busy_pct = (1.0 - (idle_delta / float(total_delta))) * 100.0
    return round(max(0.0, min(100.0, busy_pct)), 1)


def _measure_dsp_benchmark_ms(fft_window_size: int, hop_size: int) -> float:
    """Run an actual micro-benchmark of the core DSP YIN pitch detection engine and return real latency in ms."""
    sr = 22050
    t = np.linspace(0, 0.25, int(sr * 0.25), endpoint=False)
    samples = 0.5 * np.sin(2.0 * np.pi * 220.0 * t)  # A3 vocal fundamental tone
    t0 = time.perf_counter()
    _ = analyze_audio_signal(
        samples,
        analysis_sr=sr,
        orig_sr=sr,
    )
    t1 = time.perf_counter()
    return round(max(0.01, (t1 - t0) * 1000.0), 2)


_SPECTRUM_CENTERS_HZ = [
    60, 75, 90, 110, 125, 150,
    180, 215, 250, 300, 350, 420,
    500, 620, 750, 900, 1000, 1500,
    2000, 3000, 4000, 6000, 10000, 16000,
]


def _compute_real_spectrum_bands(db: Session) -> List[Dict[str, Any]]:
    """Compute real 24-band vocal spectral energy distribution using FFT on actual audio takes, or return 0% if no takes exist."""
    takes_dir = os.path.join(os.path.dirname(__file__), "..", "uploads", "takes")
    latest_file = None
    if os.path.isdir(takes_dir):
        files = [
            os.path.join(takes_dir, f)
            for f in os.listdir(takes_dir)
            if os.path.isfile(os.path.join(takes_dir, f))
        ]
        if files:
            latest_file = max(files, key=os.path.getmtime)

    if latest_file and os.path.exists(latest_file):
        try:
            with open(latest_file, "rb") as af:
                audio_bytes = af.read()
            samples, orig_sr, _ = decode_audio_bytes(audio_bytes, os.path.basename(latest_file), target_sr=22050)
            if len(samples) > 2048:
                mid = len(samples) // 2
                seg = samples[max(0, mid - 11025): min(len(samples), mid + 11025)]
                fft_vals = np.abs(np.fft.rfft(seg))
                freqs = np.fft.rfftfreq(len(seg), 1.0 / 22050)
                band_energies = []
                for center_hz in _SPECTRUM_CENTERS_HZ:
                    low = center_hz * 0.85
                    high = center_hz * 1.15
                    mask = (freqs >= low) & (freqs <= high)
                    energy = float(np.mean(fft_vals[mask] ** 2)) if np.any(mask) else 0.0
                    band_energies.append(energy)
                max_energy = max(band_energies) if band_energies else 1.0
                if max_energy <= 0.0:
                    max_energy = 1.0
                bands = []
                for idx, label in enumerate(_SPECTRUM_LABELS):
                    pct = round(min(100.0, max(0.0, (band_energies[idx] / max_energy) * 100.0)), 1)
                    bands.append({"freq_label": label, "energy_pct": pct})
                return bands
        except Exception:
            pass

    return [{"freq_label": label, "energy_pct": 0.0} for label in _SPECTRUM_LABELS]


def _get_or_init_config(db: Session) -> GlobalSystemConfig:
    cfg = db.query(GlobalSystemConfig).first()
    if not cfg:
        cfg = GlobalSystemConfig(
            pitch_tolerance_cents=20.0,
            free_tier_duration_limit=60.0,
            free_tier_daily_drills=5,
            fft_window_size=2048,
            hop_size=512,
            dsp_algorithm="YIN_v2.4",
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def _apply_user_filters(
    q,
    query: Optional[str],
    tier: Optional[str],
    status_filter: Optional[str],
):
    if query and query.strip():
        raw_q = query.strip()
        upper_q = raw_q.upper()
        matched_id = None
        if upper_q.startswith("USR-"):
            num_part = upper_q[4:].strip()
            if num_part.isdigit():
                matched_id = int(num_part)
        elif raw_q.isdigit():
            matched_id = int(raw_q)

        if matched_id is not None and matched_id > 0:
            q = q.filter(
                (User.id == matched_id)
                | (User.name.ilike(f"%{raw_q}%"))
                | (User.email.ilike(f"%{raw_q}%"))
            )
        else:
            q = q.outerjoin(VocalProfile, VocalProfile.user_id == User.id).filter(
                (User.name.ilike(f"%{raw_q}%"))
                | (User.email.ilike(f"%{raw_q}%"))
                | (VocalProfile.username.ilike(f"%{raw_q}%"))
            )

    if tier and tier.lower() != "all":
        q = q.filter(func.lower(User.tier) == tier.lower())

    if status_filter:
        sf = status_filter.lower()
        if sf == "suspended":
            q = q.filter(User.is_suspended == True)
        elif sf == "active":
            q = q.filter(User.is_suspended == False)

    return q


def _serialize_admin_user(u: User, db: Session, now: datetime) -> Dict[str, Any]:
    p = u.profile
    voice_type = (p.voice_type if p and p.voice_type else "Tenore Lirico")
    low_note = (p.lowest_note if p and p.lowest_note else "C3")
    high_note = (p.highest_note if p and p.highest_note else "A4")
    fach_str = f"{voice_type} • {low_note}-{high_note}"

    reports = u.reports or []
    session_count = len(reports)
    if session_count > 0:
        avg_stab = sum(float(r.stability or 0.0) for r in reports) / session_count
    else:
        avg_stab = float(p.stability_score if p and p.stability_score else 85.0)

    exp = _ensure_utc(u.tier_expires_at)
    raw_tier = (u.tier or "free").lower()
    if raw_tier == "free":
        exp_label = "Kuota Dasar Permanen"
    elif exp is None:
        exp_label = "Lifetime / Permanen"
    else:
        days_left = max(0, (exp - now).days)
        exp_label = f"Berlaku s.d. {_format_id_date(exp)} ({days_left} hari lagi)"

    return {
        "id": f"USR-{u.id:04d}",
        "raw_id": u.id,
        "name": u.name,
        "email": u.email,
        "username": p.username if p and p.username else f"user{u.id}",
        "role": u.role,
        "fach": fach_str,
        "voice_type": voice_type,
        "lowest_note": low_note,
        "highest_note": high_note,
        "tier": _tier_human_label(raw_tier),
        "raw_tier": raw_tier,
        "tier_expires_at": exp.isoformat() if exp else None,
        "tier_expires_label": exp_label,
        "status": "Suspended" if u.is_suspended else "Aktif",
        "is_suspended": bool(u.is_suspended),
        "pitch_stability": f"{avg_stab:.1f}%",
        "stability_num": round(avg_stab, 1),
        "sessions": f"{session_count} Sesi",
        "session_count": session_count,
        "joined": _format_id_date(u.created_at),
    }


# FR-023 User Management Table + Executive Summary
@router.get("/admin/users")
def list_admin_users(
    query: Optional[str] = Query(None),
    tier: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(12, ge=1, le=200),
    offset: int = Query(0, ge=0),
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    q = _apply_user_filters(db.query(User), query, tier, status)
    total_filtered = q.count()
    users = q.order_by(User.id.asc()).offset(offset).limit(limit).all()

    all_users = db.query(User).all()
    total_all = len(all_users)
    free_count = sum(1 for u in all_users if (u.tier or "free").lower() == "free")
    pro_count = sum(1 for u in all_users if (u.tier or "").lower() == "pro")
    premium_count = sum(1 for u in all_users if (u.tier or "").lower() == "premium")
    suspended_count = sum(1 for u in all_users if u.is_suspended)

    since_30d = now - timedelta(days=30)
    since_60d = now - timedelta(days=60)
    recent_users_30d = sum(
        1 for u in all_users
        if _ensure_utc(u.created_at) and _ensure_utc(u.created_at) >= since_30d
    )
    prev_users_30d = sum(
        1 for u in all_users
        if _ensure_utc(u.created_at) and since_60d <= _ensure_utc(u.created_at) < since_30d
    )
    if prev_users_30d > 0:
        growth_pct = ((recent_users_30d - prev_users_30d) / prev_users_30d) * 100.0
        growth_label = f"{'+' if growth_pct >= 0 else ''}{growth_pct:.1f}% MoM"
    else:
        growth_label = f"+{recent_users_30d} Baru (30h)"

    total_archived_sessions = db.query(Report).count()
    report_active_ids = {
        row[0]
        for row in db.query(Report.user_id)
        .filter(Report.created_at >= since_30d)
        .distinct()
        .all()
        if row[0] is not None
    }
    token_active_ids = {
        row[0]
        for row in db.query(RefreshToken.user_id)
        .filter(RefreshToken.created_at >= since_30d)
        .distinct()
        .all()
        if row[0] is not None
    }
    active_30d_users = len(report_active_ids.union(token_active_ids))

    active_sessions = db.query(RefreshToken).filter(
        RefreshToken.revoked == False,
        RefreshToken.expires_at >= now,
    ).count()
    audit_logs_count = db.query(AuditLog).count()

    denom = max(1, total_all)
    return {
        "total": total_filtered,
        "limit": limit,
        "offset": offset,
        "executive_summary": {
            "db_engine": _db_engine_label(),
            "total_users": total_all,
            "active_30d_users": active_30d_users,
            "total_archived_sessions": total_archived_sessions,
            "growth_label": growth_label,
            "counts": {
                "all": total_all,
                "free": free_count,
                "pro": pro_count,
                "premium": premium_count,
                "suspended": suspended_count,
            },
            "percentages": {
                "free": round((free_count / denom) * 100, 1),
                "pro": round((pro_count / denom) * 100, 1),
                "premium": round((premium_count / denom) * 100, 1),
            },
            "security": {
                "suspended_count": suspended_count,
                "active_sessions": active_sessions,
                "audit_logs_count": audit_logs_count,
            },
        },
        "users": [_serialize_admin_user(u, db, now) for u in users],
    }


# FR-023 Export Filtered Users CSV
@router.get("/admin/users/export.csv")
def export_admin_users_csv(
    query: Optional[str] = Query(None),
    tier: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    q = _apply_user_filters(db.query(User), query, tier, status)
    users = q.order_by(User.id.asc()).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "ID", "Nama", "Email", "Username", "Role", "Fach & Register",
        "Tier", "Masa Berlaku Tier", "Status", "Stabilitas Pitch", "Total Sesi", "Terdaftar",
    ])
    for u in users:
        row = _serialize_admin_user(u, db, now)
        writer.writerow([
            row["id"], row["name"], row["email"], row["username"], row["role"],
            row["fach"], row["tier"], row["tier_expires_label"], row["status"],
            row["pitch_stability"], row["session_count"], row["joined"],
        ])

    csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="VocalSense_Manajemen_Pengguna.csv"'},
    )


# FR-023 Manual Tier Adjustment with Duration & Audit Logging
@router.put("/admin/users/{user_id}/tier")
def update_user_tier(
    user_id: int,
    body: UserTierUpdateIn,
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan.")

    now = datetime.now(timezone.utc)
    old_tier = (target_user.tier or "free").lower()
    new_tier = body.tier.lower()
    duration_mode = (body.duration_mode or "30d").lower()

    if new_tier == "free" or duration_mode == "lifetime":
        new_expires_at = None
    else:
        days_map = {"30d": 30, "90d": 90, "365d": 365}
        days_add = days_map.get(duration_mode, 30)
        cur_exp = _ensure_utc(target_user.tier_expires_at)
        base_dt = cur_exp if (old_tier == new_tier and cur_exp and cur_exp > now) else now
        new_expires_at = base_dt + timedelta(days=days_add)

    target_user.tier = new_tier
    target_user.tier_expires_at = new_expires_at
    target_user.updated_at = now

    audit = AuditLog(
        actor_id=admin.id,
        target_entity="user",
        target_id=str(target_user.id),
        action="TIER_OVERRIDE",
        reason=body.reason,
        details_json=json.dumps({
            "old_tier": old_tier,
            "new_tier": new_tier,
            "duration_mode": duration_mode,
            "tier_expires_at": new_expires_at.isoformat() if new_expires_at else "lifetime/none",
        }),
    )
    db.add(audit)
    db.commit()

    return {
        "status": "ok",
        "message": f"Tier pengguna #{target_user.id} ({target_user.name}) berhasil diubah dari {old_tier} ke {new_tier}.",
        "user_id": target_user.id,
        "tier": target_user.tier,
        "tier_expires_at": new_expires_at.isoformat() if new_expires_at else None,
    }


# FR-023 Account Suspension Toggle with Session Revocation & Audit Logging
@router.put("/admin/users/{user_id}/suspend")
def toggle_user_suspension(
    user_id: int,
    body: UserSuspendUpdateIn,
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan.")

    if target_user.id == admin.id and body.is_suspended:
        raise HTTPException(status_code=400, detail="Anda tidak dapat menangguhkan akun administrator Anda sendiri.")

    old_state = bool(target_user.is_suspended)
    target_user.is_suspended = bool(body.is_suspended)
    target_user.updated_at = datetime.now(timezone.utc)

    revoked_count = 0
    if body.is_suspended:
        revoked_count = (
            db.query(RefreshToken)
            .filter(RefreshToken.user_id == target_user.id, RefreshToken.revoked == False)
            .update({"revoked": True}, synchronize_session=False)
        )

    audit = AuditLog(
        actor_id=admin.id,
        target_entity="user",
        target_id=str(target_user.id),
        action="ACCOUNT_SUSPEND" if body.is_suspended else "ACCOUNT_UNSUSPEND",
        reason=body.reason,
        details_json=json.dumps({
            "old_suspended": old_state,
            "new_suspended": bool(body.is_suspended),
            "revoked_refresh_tokens": revoked_count,
        }),
    )
    db.add(audit)
    db.commit()

    action_text = "ditangguhkan (suspended)" if body.is_suspended else "diaktifkan kembali"
    return {
        "status": "ok",
        "message": f"Akun pengguna #{target_user.id} ({target_user.name}) berhasil {action_text}.",
        "user_id": target_user.id,
        "is_suspended": target_user.is_suspended,
        "revoked_tokens": revoked_count,
    }


def _range_window(range_key: str, now: datetime) -> Tuple[datetime, datetime, int, str]:
    rk = (range_key or "30d").lower()
    if rk == "7d":
        return (now - timedelta(days=7), now, 7, "7 Hari Terakhir")
    if rk == "ytd":
        start = datetime(now.year, 1, 1, tzinfo=timezone.utc)
        days = max(1, (now - start).days + 1)
        return (start, now, days, f"Tahun Berjalan ({now.year})")
    return (now - timedelta(days=30), now, 30, "30 Hari Terakhir")


def _tx_effective_dt(tx: FinancialTransaction) -> datetime:
    dt = _ensure_utc(tx.settlement_time) or _ensure_utc(tx.created_at)
    return dt or datetime.now(timezone.utc)


def _build_live_telemetry(db: Session, now: datetime) -> Dict[str, Any]:
    cfg = _get_or_init_config(db)
    hop_size = getattr(cfg, "hop_size", 512) or 512
    fft_size = cfg.fft_window_size or 2048

    total_users = db.query(func.count(User.id)).scalar() or 0
    total_reports_count = db.query(func.count(Report.id)).scalar() or 0
    pending_count = (
        db.query(func.count(FinancialTransaction.id))
        .filter(func.lower(FinancialTransaction.status) == "pending")
        .scalar()
        or 0
    )

    db_t0 = time.perf_counter()
    db.query(func.count(User.id)).scalar()
    db_ping_ms = round((time.perf_counter() - db_t0) * 1000.0, 2)
    dsp_latency_ms = _measure_dsp_benchmark_ms(fft_size, hop_size)

    ram_used_gb, ram_total_gb, ram_pct = _get_host_memory_gb()
    cpu_pct = _get_host_cpu_pct()
    cpu_threads = os.cpu_count() or 1

    takes_dir = os.path.join(os.path.dirname(__file__), "..", "uploads", "takes")
    audio_files_count = 0
    audio_bytes = 0
    if os.path.isdir(takes_dir):
        for fname in os.listdir(takes_dir):
            fpath = os.path.join(takes_dir, fname)
            if os.path.isfile(fpath):
                audio_files_count += 1
                audio_bytes += os.path.getsize(fpath)
    audio_storage_mb = round(audio_bytes / (1024.0 * 1024.0), 2)

    active_sessions = db.query(RefreshToken).filter(
        RefreshToken.revoked == False,
        RefreshToken.expires_at >= now,
    ).count()

    fft_resolution_hz = round(48000.0 / max(1, fft_size), 1)
    hop_duration_ms = round((hop_size / 48000.0) * 1000.0, 1)

    telemetry_nodes = [
        {
            "name": "Engine DSP Core",
            "meta": f"{cfg.dsp_algorithm} • FFT {fft_size} / Hop {hop_size}",
            "metric": f"{dsp_latency_ms:.2f} ms",
            "status": "Aktif",
        },
        {
            "name": f"Basis Data ({_db_engine_label()})",
            "meta": f"{total_users} akun • {total_reports_count} rapor tersimpan",
            "metric": f"{db_ping_ms:.2f} ms",
            "status": "Sinkron",
        },
        {
            "name": "Memori & CPU Host Server",
            "meta": f"CPU {cpu_pct:.1f}% ({cpu_threads} Threads) • {ram_used_gb} / {ram_total_gb} GB RAM",
            "metric": f"{cpu_pct:.1f}% CPU",
            "status": f"{ram_pct:.0f}% RAM",
        },
        {
            "name": "Penyimpanan Audio Studio",
            "meta": f"{audio_files_count} berkas take WebM/WAV • {audio_storage_mb:.2f} MB",
            "metric": f"{active_sessions} Sesi",
            "status": "Siap",
        },
    ]

    local_now = datetime.now()
    return {
        "db_engine": _db_engine_label(),
        "db_ping_ms": db_ping_ms,
        "dsp_latency_ms": dsp_latency_ms,
        "cpu_load_pct": cpu_pct,
        "cpu_threads": cpu_threads,
        "ram_used_gb": ram_used_gb,
        "ram_total_gb": ram_total_gb,
        "ram_pct": ram_pct,
        "audio_files_count": audio_files_count,
        "audio_storage_mb": audio_storage_mb,
        "active_sessions": active_sessions,
        "pending_tx_count": pending_count,
        "fft_window_size": fft_size,
        "hop_size": hop_size,
        "fft_resolution_hz": fft_resolution_hz,
        "hop_duration_ms": hop_duration_ms,
        "dsp_algorithm": cfg.dsp_algorithm,
        "sampled_at": local_now.strftime("%H:%M:%S"),
        "nodes": telemetry_nodes,
        "spectrum_bands": _compute_real_spectrum_bands(db),
    }


@router.get("/admin/telemetry")
def get_admin_telemetry(
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    return _build_live_telemetry(db, datetime.now(timezone.utc))


# FR-024 Financial & AI Telemetry Analytics (100% Real DB + OS Telemetry)
@router.get("/admin/analytics")
def get_admin_analytics(
    range_key: str = Query("30d", alias="range", pattern="^(7d|30d|ytd)$"),
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    start_dt, end_dt, period_days, range_label = _range_window(range_key, now)
    prev_start_dt = start_dt - timedelta(days=period_days)

    all_txs = db.query(FinancialTransaction).order_by(FinancialTransaction.created_at.desc()).all()
    settled_all = [t for t in all_txs if (t.status or "").lower() == "settled"]
    pending_count = sum(1 for t in all_txs if (t.status or "").lower() == "pending")

    settled_in_range = [t for t in settled_all if start_dt <= _tx_effective_dt(t) <= end_dt]
    settled_prev_range = [t for t in settled_all if prev_start_dt <= _tx_effective_dt(t) < start_dt]

    total_revenue = sum(float(t.amount or 0.0) for t in settled_in_range)
    prev_revenue = sum(float(t.amount or 0.0) for t in settled_prev_range)
    revenue_delta = total_revenue - prev_revenue

    if prev_revenue > 0:
        growth_pct = (revenue_delta / prev_revenue) * 100.0
        growth_pct_label = f"{'+' if growth_pct >= 0 else ''}{growth_pct:.1f}% vs periode lalu"
    else:
        growth_pct_label = f"{len(settled_in_range)} transaksi settled"

    daily_avg = total_revenue / max(1, period_days)
    total_users = db.query(User).count()
    arpu = round(total_revenue / max(1, total_users), 0)

    # Revenue curve buckets based on real transactions
    revenue_curve: List[Dict[str, Any]] = []
    rk = range_key.lower()
    if rk == "7d":
        for i in range(6, -1, -1):
            day_dt = (now - timedelta(days=i)).date()
            day_txs = [t for t in settled_in_range if _tx_effective_dt(t).date() == day_dt]
            amt = sum(float(t.amount or 0.0) for t in day_txs)
            revenue_curve.append({
                "label": f"{day_dt.day:02d} {_MONTH_ID.get(day_dt.month, 'Jan')}",
                "amount": round(amt, 0),
                "formatted": _format_rupiah(amt),
                "tx_count": len(day_txs),
            })
    elif rk == "ytd":
        for m in range(1, now.month + 1):
            m_txs = [
                t for t in settled_in_range
                if _tx_effective_dt(t).year == now.year and _tx_effective_dt(t).month == m
            ]
            amt = sum(float(t.amount or 0.0) for t in m_txs)
            revenue_curve.append({
                "label": _MONTH_ID.get(m, str(m)),
                "amount": round(amt, 0),
                "formatted": _format_rupiah(amt),
                "tx_count": len(m_txs),
            })
    else:
        # 30d divided into 6 chronological 5-day buckets
        for b in range(6):
            b_start = start_dt + timedelta(days=b * 5)
            b_end = start_dt + timedelta(days=(b + 1) * 5) if b < 5 else end_dt + timedelta(seconds=1)
            b_txs = [t for t in settled_in_range if b_start <= _tx_effective_dt(t) < b_end]
            amt = sum(float(t.amount or 0.0) for t in b_txs)
            revenue_curve.append({
                "label": _format_id_short(b_end - timedelta(days=1) if b < 5 else end_dt),
                "amount": round(amt, 0),
                "formatted": _format_rupiah(amt),
                "tx_count": len(b_txs),
            })

    peak_bucket = max(revenue_curve, key=lambda x: x["amount"], default={"label": "-", "amount": 0, "tx_count": 0})
    peak_day_label = (
        f"Puncak {peak_bucket['label']}: {_format_compact_rupiah(peak_bucket['amount'])}"
        if peak_bucket["amount"] > 0
        else "Belum ada transaksi settled"
    )
    peak_callout = (
        f"{peak_bucket['label']} (Puncak): {_format_rupiah(peak_bucket['amount'])} • {peak_bucket['tx_count']} Transaksi"
        if peak_bucket["amount"] > 0
        else "Belum ada puncak transaksi pada periode ini"
    )

    # Real payment method distribution (honest empty [] if none)
    method_totals: Dict[str, Dict[str, Any]] = {}
    for t in settled_in_range:
        m = t.payment_method or "QRIS"
        if m not in method_totals:
            method_totals[m] = {"count": 0, "amount": 0.0}
        method_totals[m]["count"] += 1
        method_totals[m]["amount"] += float(t.amount or 0.0)

    denom_amt = max(1.0, sum(v["amount"] for v in method_totals.values()))
    payment_method_distribution = sorted(
        [
            {
                "method": m,
                "count": v["count"],
                "amount": round(v["amount"], 0),
                "amount_formatted": _format_compact_rupiah(v["amount"]),
                "percentage": round((v["amount"] / denom_amt) * 100.0, 1),
            }
            for m, v in method_totals.items()
        ],
        key=lambda item: item["amount"],
        reverse=True,
    )

    # Real settlement / latest transaction stream
    user_map = {u.id: u for u in db.query(User).all()}
    settlement_stream = []
    for t in all_txs[:12]:
        u = user_map.get(t.user_id)
        eff_dt = _tx_effective_dt(t)
        raw_st = (t.status or "pending").lower()
        st_label = "Berhasil" if raw_st == "settled" else ("Menunggu" if raw_st == "pending" else raw_st.capitalize())
        settlement_stream.append({
            "order_id": t.transaction_ref,
            "singer": u.name if u else "Penyanyi",
            "email": u.email if u else "-",
            "plan_label": _plan_human_label(t.plan_id),
            "amount": _format_rupiah(t.amount),
            "method": t.payment_method or "QRIS",
            "status": st_label,
            "raw_status": raw_st,
            "relative_time": _format_relative_time(eff_dt, now),
            "time": eff_dt.strftime("%H:%M • %d %b"),
        })

    # Real report & audio storage metrics
    reports_in_range = db.query(Report).filter(Report.created_at >= start_dt).all()
    total_reports_count = db.query(Report).count()
    throughput_sessions = len(reports_in_range)
    throughput_daily_avg = round(throughput_sessions / max(1, period_days), 1)
    avg_pitch_accuracy = (
        round(sum(float(r.pitch_accuracy or 0.0) for r in reports_in_range) / len(reports_in_range), 1)
        if reports_in_range
        else 0.0
    )

    cfg = _get_or_init_config(db)
    hop_size = getattr(cfg, "hop_size", 512) or 512
    fft_size = cfg.fft_window_size or 2048
    compute_telemetry = _build_live_telemetry(db, now)
    dsp_latency_ms = compute_telemetry["dsp_latency_ms"]

    return {
        "summary": {
            "range": rk,
            "range_label": range_label,
            "total_revenue": _format_rupiah(total_revenue),
            "total_revenue_raw": round(total_revenue, 0),
            "delta_label": f"{'+' if revenue_delta >= 0 else ''}{_format_compact_rupiah(abs(revenue_delta))}",
            "growth_pct_label": growth_pct_label,
            "daily_average": _format_rupiah(daily_avg),
            "peak_day_label": peak_day_label,
            "settled_count": len(settled_in_range),
            "pending_count": pending_count,
            "total_users": total_users,
            "arpu": _format_rupiah(arpu),
            "throughput_sessions": throughput_sessions,
            "throughput_daily_avg": throughput_daily_avg,
            "avg_pitch_accuracy": avg_pitch_accuracy,
            "dsp_latency_ms": dsp_latency_ms,
            "dsp_meta_label": f"{cfg.dsp_algorithm} • Toleransi ±{int(cfg.pitch_tolerance_cents)}c",
        },
        "revenue_curve": revenue_curve,
        "peak_callout": peak_callout,
        "payment_method_distribution": payment_method_distribution,
        "settlement_stream": settlement_stream,
        "compute_telemetry": compute_telemetry,
        "global_config": {
            "pitch_tolerance_cents": cfg.pitch_tolerance_cents,
            "free_tier_duration_limit": cfg.free_tier_duration_limit,
            "free_tier_daily_drills": cfg.free_tier_daily_drills,
            "fft_window_size": fft_size,
            "hop_size": hop_size,
            "dsp_algorithm": cfg.dsp_algorithm,
        },
    }


# FR-024 Export Financial Journal CSV
@router.get("/admin/analytics/export.csv")
def export_admin_analytics_csv(
    range_key: str = Query("30d", alias="range", pattern="^(7d|30d|ytd)$"),
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    start_dt, end_dt, _, _ = _range_window(range_key, now)
    txs = db.query(FinancialTransaction).order_by(FinancialTransaction.created_at.desc()).all()
    user_map = {u.id: u for u in db.query(User).all()}

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Order ID", "Nama Penyanyi", "Email", "Paket", "Metode Bayar",
        "Nominal (IDR)", "Diskon (IDR)", "PPN (IDR)", "Status", "Waktu Transaksi (UTC)",
    ])
    for t in txs:
        eff_dt = _tx_effective_dt(t)
        if not (start_dt <= eff_dt <= end_dt):
            continue
        u = user_map.get(t.user_id)
        writer.writerow([
            t.transaction_ref,
            u.name if u else "Penyanyi",
            u.email if u else "-",
            _plan_human_label(t.plan_id),
            t.payment_method or "QRIS",
            int(round(t.amount or 0)),
            int(round(t.discount_amount or 0)),
            int(round(t.tax_amount or 0)),
            t.status,
            eff_dt.isoformat(),
        ])

    csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="VocalSense_Laporan_Finansial.csv"'},
    )


# FR-024 Global System Tuning Configuration
@router.get("/admin/config")
@router.get("/admin/tuning-params")
def get_global_config(
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    cfg = _get_or_init_config(db)
    return {
        "pitch_tolerance_cents": cfg.pitch_tolerance_cents,
        "free_tier_duration_limit": cfg.free_tier_duration_limit,
        "free_tier_daily_drills": cfg.free_tier_daily_drills,
        "fft_window_size": cfg.fft_window_size,
        "hop_size": getattr(cfg, "hop_size", 512) or 512,
        "dsp_algorithm": cfg.dsp_algorithm,
        "updated_at": cfg.updated_at.isoformat() if cfg.updated_at else None,
    }


@router.put("/admin/config")
@router.put("/admin/tuning-params")
def update_global_config(
    body: GlobalConfigUpdateIn,
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    cfg = _get_or_init_config(db)

    old_vals = {
        "pitch_tolerance_cents": cfg.pitch_tolerance_cents,
        "free_tier_duration_limit": cfg.free_tier_duration_limit,
        "free_tier_daily_drills": cfg.free_tier_daily_drills,
        "fft_window_size": cfg.fft_window_size,
        "hop_size": getattr(cfg, "hop_size", 512) or 512,
        "dsp_algorithm": cfg.dsp_algorithm,
    }

    if body.pitch_tolerance_cents is not None:
        cfg.pitch_tolerance_cents = body.pitch_tolerance_cents
    if body.free_tier_duration_limit is not None:
        cfg.free_tier_duration_limit = body.free_tier_duration_limit
    if body.free_tier_daily_drills is not None:
        cfg.free_tier_daily_drills = body.free_tier_daily_drills
    if body.fft_window_size is not None:
        cfg.fft_window_size = body.fft_window_size
    if body.hop_size is not None:
        cfg.hop_size = body.hop_size
    if body.dsp_algorithm is not None:
        cfg.dsp_algorithm = body.dsp_algorithm

    cfg.updated_by = admin.id
    cfg.updated_at = datetime.now(timezone.utc)

    new_vals = {
        "pitch_tolerance_cents": cfg.pitch_tolerance_cents,
        "free_tier_duration_limit": cfg.free_tier_duration_limit,
        "free_tier_daily_drills": cfg.free_tier_daily_drills,
        "fft_window_size": cfg.fft_window_size,
        "hop_size": cfg.hop_size,
        "dsp_algorithm": cfg.dsp_algorithm,
    }

    audit = AuditLog(
        actor_id=admin.id,
        target_entity="system_config",
        target_id=str(cfg.id or 1),
        action="CONFIG_UPDATE",
        reason=body.reason,
        details_json=json.dumps({"old": old_vals, "new": new_vals}),
    )
    db.add(audit)
    db.commit()
    db.refresh(cfg)

    return {
        "status": "ok",
        "message": "Konfigurasi global sistem AI berhasil diperbarui.",
        "config": new_vals,
    }


@router.post("/admin/config/reset")
def reset_global_config(
    reason: Optional[str] = Query("Reset parameter sistem ke standar pabrik Konservatori (SD-24)"),
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    cfg = _get_or_init_config(db)
    old_vals = {
        "pitch_tolerance_cents": cfg.pitch_tolerance_cents,
        "free_tier_duration_limit": cfg.free_tier_duration_limit,
        "free_tier_daily_drills": cfg.free_tier_daily_drills,
        "fft_window_size": cfg.fft_window_size,
        "hop_size": getattr(cfg, "hop_size", 512) or 512,
        "dsp_algorithm": cfg.dsp_algorithm,
    }

    cfg.pitch_tolerance_cents = 20.0
    cfg.free_tier_duration_limit = 60.0
    cfg.free_tier_daily_drills = 5
    cfg.fft_window_size = 2048
    cfg.hop_size = 512
    cfg.dsp_algorithm = "YIN_v2.4"
    cfg.updated_by = admin.id
    cfg.updated_at = datetime.now(timezone.utc)

    new_vals = {
        "pitch_tolerance_cents": 20.0,
        "free_tier_duration_limit": 60.0,
        "free_tier_daily_drills": 5,
        "fft_window_size": 2048,
        "hop_size": 512,
        "dsp_algorithm": "YIN_v2.4",
    }

    audit = AuditLog(
        actor_id=admin.id,
        target_entity="system_config",
        target_id=str(cfg.id or 1),
        action="CONFIG_RESET",
        reason=reason or "Reset parameter sistem ke standar pabrik",
        details_json=json.dumps({"old": old_vals, "new": new_vals}),
    )
    db.add(audit)
    db.commit()
    db.refresh(cfg)

    return {
        "status": "ok",
        "message": "Konfigurasi sistem berhasil dikembalikan ke standar pabrik Konservatori (±20 Cents).",
        "config": new_vals,
    }


@router.get("/admin/audit-logs")
def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    actor_ids = {l.actor_id for l in logs if l.actor_id}
    actors = (
        {u.id: u for u in db.query(User).filter(User.id.in_(actor_ids)).all()}
        if actor_ids
        else {}
    )
    return [
        {
            "id": l.id,
            "actor_id": l.actor_id,
            "actor_name": actors[l.actor_id].name if l.actor_id in actors else "Sistem",
            "actor_email": actors[l.actor_id].email if l.actor_id in actors else "-",
            "target_entity": l.target_entity,
            "target_id": l.target_id,
            "action": l.action,
            "reason": l.reason,
            "details": json.loads(l.details_json) if l.details_json else None,
            "created_at": l.created_at.isoformat(),
            "created_at_formatted": _ensure_utc(l.created_at).strftime("%d %b %Y • %H:%M UTC"),
        }
        for l in logs
    ]
