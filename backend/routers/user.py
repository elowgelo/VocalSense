import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import struct
import time
import urllib.parse
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, Depends, HTTPException, Response, status, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import get_db
from dsp import note_to_midi, midi_to_note_name
from models import User, VocalProfile, Report, AuditLog, RefreshToken
from schemas import ProfileIn, ChangePasswordIn, TotpVerifyIn
from security import get_current_user, get_optional_user, hash_password, verify_password

router = APIRouter(tags=["User Profile"])

AVATARS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "uploads", "avatars"))
TAKES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "uploads", "takes"))
MAX_AVATAR_BYTES = 5 * 1024 * 1024  # 5 MB

TIER_STORAGE_QUOTA = {
    "free": 100 * 1024 * 1024,          # 100 MB
    "pro": 10 * 1024 * 1024 * 1024,     # 10 GB
    "premium": 50 * 1024 * 1024 * 1024, # 50 GB
}

ID_MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agt", "Sep", "Okt", "Nov", "Des"]


def _format_id_short_date(dt: Optional[datetime]) -> str:
    if not dt:
        return "—"
    m_idx = max(0, min(11, dt.month - 1))
    return f"{dt.day:02d} {ID_MONTHS_SHORT[m_idx]}"


def _note_to_hz(note_name: str, tuning_a4: int = 440) -> float:
    midi = note_to_midi(note_name)
    if midi is None:
        return float(tuning_a4)
    return round(float(tuning_a4) * (2.0 ** ((midi - 69) / 12.0)), 1)


def _generate_totp_code(secret_b32: str, counter: int) -> str:
    padded = secret_b32.strip().upper()
    rem = len(padded) % 8
    if rem:
        padded += "=" * (8 - rem)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return f"{code_int % 1000000:06d}"


def verify_totp_code(secret_b32: Optional[str], code: Optional[str], window: int = 1) -> bool:
    if not secret_b32 or not code:
        return False
    clean_code = re.sub(r"\s+", "", code)
    if not re.fullmatch(r"\d{6}", clean_code):
        return False
    current_step = int(time.time()) // 30
    for delta in range(-window, window + 1):
        expected = _generate_totp_code(secret_b32, current_step + delta)
        if hmac.compare_digest(expected, clean_code):
            return True
    return False


def consume_backup_code(profile: VocalProfile, code: Optional[str]) -> bool:
    if not profile or not profile.backup_codes_json or not code:
        return False
    clean = code.strip().upper()
    try:
        codes = json.loads(profile.backup_codes_json)
    except Exception:
        return False
    if not isinstance(codes, list):
        return False
    for idx, item in enumerate(codes):
        if hmac.compare_digest(str(item).upper(), clean):
            codes.pop(idx)
            profile.backup_codes_json = json.dumps(codes)
            return True
    return False


def ensure_profile_exists(user: User, db: Session) -> VocalProfile:
    profile = user.profile
    created = False
    if not profile:
        profile = VocalProfile(
            user_id=user.id,
            lowest_note="C3",
            highest_note="A4",
            vocal_range_semitones=21.0,
            voice_type="Tenore Lirico",
            stability_score=0.0,
        )
        db.add(profile)
        db.flush()
        created = True

    if not profile.username:
        base_raw = (user.email.split("@")[0] if user.email and "@" in user.email else user.name or f"user{user.id}")
        base_clean = re.sub(r"[^a-z0-9._-]", "", base_raw.lower())[:40] or f"vokalis{user.id}"
        candidate = base_clean
        conflict = db.query(VocalProfile).filter(
            VocalProfile.username == candidate,
            VocalProfile.user_id != user.id,
        ).first()
        if conflict:
            candidate = f"{base_clean}_{user.id}"
        profile.username = candidate
        created = True

    if created:
        db.commit()
        db.refresh(profile)
    return profile


def _compute_streak_metrics(reports: List[Report]) -> tuple[int, int]:
    unique_dates = sorted({r.created_at.date() for r in reports if r.created_at})
    if not unique_dates:
        return 0, 0

    longest = 1
    run = 1
    for i in range(1, len(unique_dates)):
        if (unique_dates[i] - unique_dates[i - 1]).days == 1:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 1

    today = datetime.now(timezone.utc).date()
    date_set = set(unique_dates)
    cursor = today if today in date_set else (today - timedelta(days=1))
    current = 0
    while cursor in date_set:
        current += 1
        cursor = cursor - timedelta(days=1)

    return current, longest


def _extract_report_notes(r: Report) -> List[Dict[str, Any]]:
    for raw in (r.piano_roll_data, r.notes_detected):
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list) and parsed:
                return [item for item in parsed if isinstance(item, dict)]
        except Exception:
            continue
    return []


def build_full_profile_payload(user: User, db: Session, is_owner: bool = True) -> Dict[str, Any]:
    profile = ensure_profile_exists(user, db)
    reports = (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.created_at.desc())
        .all()
    )

    total_sessions = len(reports)
    if total_sessions > 0:
        avg_stability = round(sum((r.stability or r.overall_score or 0.0) for r in reports) / total_sessions, 1)
        avg_accuracy = round(sum((r.pitch_accuracy or r.overall_score or 0.0) for r in reports) / total_sessions, 1)
    else:
        avg_stability = round(profile.stability_score or 0.0, 1)
        avg_accuracy = 0.0

    current_streak, longest_streak = _compute_streak_metrics(reports)

    # XP & Vocal Level synchronized with /analytics/streak
    claimed_xp = (
        db.query(AuditLog)
        .filter(
            AuditLog.actor_id == user.id,
            AuditLog.action.in_(["DAILY_STREAK_CLAIM", "STREAK_DAILY_CLAIM"])
        )
        .count()
    ) * 100
    total_xp = int(total_sessions * 60 + current_streak * 25 + claimed_xp)
    vocal_level = 1 + (total_xp // 250)
    if vocal_level >= 8:
        level_badge = "Virtuoso"
    elif vocal_level >= 5:
        level_badge = "Konservatori"
    elif vocal_level >= 3:
        level_badge = "Vokalis"
    else:
        level_badge = "Pemula"

    # Vocal range octaves
    low_note = profile.lowest_note or "C3"
    high_note = profile.highest_note or "A4"
    low_midi = note_to_midi(low_note)
    high_midi = note_to_midi(high_note)
    if low_midi is not None and high_midi is not None and high_midi >= low_midi:
        semitones = float(high_midi - low_midi)
    else:
        semitones = float(profile.vocal_range_semitones or 21.0)
    vocal_range_octaves = round(semitones / 12.0, 1)

    tuning_hz = profile.tuning_standard_hz or 440

    # Resonance balance (Chest < D4 [MIDI 62], Head >= D4) & peak note per report
    chest_frames = 0
    head_frames = 0
    featured_recordings = []

    for idx, r in enumerate(reports):
        notes = _extract_report_notes(r)
        peak_midi = None
        peak_note_str = high_note
        peak_hz = _note_to_hz(high_note, tuning_hz)

        for n in notes:
            note_label = n.get("note")
            freq_val = n.get("freq") or n.get("frequency")
            m = note_to_midi(note_label) if isinstance(note_label, str) else None
            if m is not None:
                if m < 62:
                    chest_frames += 1
                else:
                    head_frames += 1
                if peak_midi is None or m > peak_midi:
                    peak_midi = m
                    peak_note_str = note_label
                    peak_hz = round(float(freq_val), 1) if isinstance(freq_val, (int, float)) and freq_val > 0 else _note_to_hz(note_label, tuning_hz)

        if idx < 4:
            sr_khz = round((r.sample_rate or 48000) / 1000, 1)
            sr_label = f"{int(sr_khz)} kHz" if sr_khz.is_integer() else f"{sr_khz} kHz"
            featured_recordings.append({
                "id": r.id,
                "song_title": r.song_title or f"Sesi Vokal #{r.id}",
                "subtitle": f"Take #{r.id}, {sr_label} Studio",
                "pitch_accuracy": round(r.pitch_accuracy or r.overall_score or 0.0, 1),
                "overall_score": round(r.overall_score or 0.0, 1),
                "duration_seconds": round(float(r.duration_seconds or 0.0), 1),
                "sample_rate": r.sample_rate or 48000,
                "audio_url": r.audio_url,
                "peak_note": peak_note_str,
                "peak_freq_hz": peak_hz,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            })

    total_frames = chest_frames + head_frames
    if total_frames > 0:
        chest_pct = round((chest_frames / total_frames) * 100)
        head_pct = 100 - chest_pct
    else:
        chest_pct = 50
        head_pct = 50

    # Activity heatmap for current year
    current_year = datetime.now(timezone.utc).year
    daily_counts: Dict[str, int] = {}
    total_year_sessions = 0
    for r in reports:
        if r.created_at and r.created_at.year == current_year:
            d_str = r.created_at.date().isoformat()
            daily_counts[d_str] = daily_counts.get(d_str, 0) + 1
            total_year_sessions += 1

    if reports:
        latest = reports[0]
        latest_date = _format_id_short_date(latest.created_at)
        latest_day_count = daily_counts.get(latest.created_at.date().isoformat(), 1) if latest.created_at else 1
        latest_acc = round(latest.pitch_accuracy or latest.overall_score or 0.0, 1)
        last_session_summary = f"{latest_date}, {latest_day_count} Sesi (Akurasi {latest_acc}%)"
    else:
        last_session_summary = "Belum ada sesi latihan tercatat"

    hidden_heatmap = (not is_owner) and (not bool(profile.share_activity_feed))
    if hidden_heatmap:
        daily_counts = {}

    # Achievements derived from real DB history
    best_stability = max(((r.stability or r.overall_score or 0.0) for r in reports), default=0.0)
    best_resonance = max(((r.resonance or r.overall_score or 0.0) for r in reports), default=0.0)
    first_report_date = _format_id_short_date(reports[-1].created_at) if reports else "Belum Diraih"
    latest_report_date = _format_id_short_date(reports[0].created_at) if reports else "Belum Diraih"

    achievements = [
        {
            "id": "range_master",
            "title": "Kalibrasi Rentang & Passaggio",
            "subtitle": f"Rentang aktif {vocal_range_octaves:.1f} oktaf terkalibrasi",
            "badge": f"{vocal_range_octaves:.1f} Oktaf",
            "unlocked": semitones >= 12.0,
            "date_label": _format_id_short_date(profile.updated_at) if semitones >= 12.0 else "Target 1 Oktaf",
        },
        {
            "id": "vibrato_pitch",
            "title": f"Stabilitas & Kontrol Nada ({best_stability:.1f}%)" if total_sessions else "Stabilitas & Kontrol Nada",
            "subtitle": f"Skor stabilitas pitch tertinggi {best_stability:.1f}%",
            "badge": "Grade A" if best_stability >= 85 else ("Aktif" if best_stability >= 70 else "Target 70%"),
            "unlocked": total_sessions >= 1 and best_stability >= 70.0,
            "date_label": latest_report_date if best_stability >= 70.0 else "Belum Diraih",
        },
        {
            "id": "streak_consistency",
            "title": f"Konsistensi Latihan {max(longest_streak, 1)} Hari" if total_sessions else "Konsistensi Latihan Harian",
            "subtitle": f"Streak aktif {current_streak} hari (rekor {longest_streak} hari)",
            "badge": "Aktif" if current_streak >= 1 else ("Tercatat" if total_sessions >= 1 else "0 Hari"),
            "unlocked": total_sessions >= 1 and longest_streak >= 1,
            "date_label": first_report_date if total_sessions >= 1 else "Belum Diraih",
        },
        {
            "id": "resonance_formant",
            "title": "Puncak Resonansi Vokal",
            "subtitle": f"Skor resonansi formant tertinggi {best_resonance:.1f}%",
            "badge": "Mahir" if best_resonance >= 85 else ("Terkalibrasi" if best_resonance >= 75 else "Target 75%"),
            "unlocked": total_sessions >= 1 and best_resonance >= 75.0,
            "date_label": latest_report_date if best_resonance >= 75.0 else "Belum Diraih",
        },
    ]

    # Real disk storage calculation (takes + avatar)
    cloud_storage_bytes = 0
    seen_files = set()
    for r in reports:
        if r.audio_url and "/audio/" in r.audio_url:
            fname = os.path.basename(r.audio_url)
            if fname and fname not in seen_files:
                seen_files.add(fname)
                fpath = os.path.join(TAKES_DIR, fname)
                if os.path.isfile(fpath):
                    cloud_storage_bytes += os.path.getsize(fpath)
    if profile.avatar_url and "/avatars/" in profile.avatar_url:
        afname = os.path.basename(profile.avatar_url)
        afpath = os.path.join(AVATARS_DIR, afname)
        if os.path.isfile(afpath):
            cloud_storage_bytes += os.path.getsize(afpath)
        elif profile.avatar_data:
            cloud_storage_bytes += (len(profile.avatar_data) * 3) // 4

    quota_bytes = TIER_STORAGE_QUOTA.get((user.tier or "free").lower(), TIER_STORAGE_QUOTA["free"])

    active_sessions_count = 0
    if is_owner:
        now_utc = datetime.now(timezone.utc)
        active_sessions_count = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked == False,
                RefreshToken.expires_at > now_utc,
            )
            .count()
        )

    valid_avatar_url = profile.resolved_avatar_url()

    return {
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email if is_owner else None,
            "role": user.role,
            "tier": user.tier,
            "tier_expires_at": user.tier_expires_at.isoformat() if user.tier_expires_at else None,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "avatar_url": valid_avatar_url,
        },
        "profile": {
            "username": profile.username,
            "institution": profile.institution or "",
            "bio": profile.bio or "",
            "lowest_note": low_note,
            "highest_note": high_note,
            "vocal_range_semitones": semitones,
            "vocal_range_octaves": vocal_range_octaves,
            "voice_type": profile.voice_type or "Tenore Lirico",
            "stability_score": avg_stability,
            "favorite_genre": profile.favorite_genre or "Pop & Klasik",
            "avatar_url": valid_avatar_url,
            "tuning_standard_hz": tuning_hz,
            "input_device_label": profile.input_device_label or "",
            "output_device_label": profile.output_device_label or "",
            "preferred_sample_rate": profile.preferred_sample_rate or 48000,
            "preferred_buffer_size": profile.preferred_buffer_size or 128,
            "daily_goal_minutes": profile.daily_goal_minutes or 30,
            "reminder_time": profile.reminder_time or "19:00",
            "is_public_profile": bool(profile.is_public_profile),
            "share_activity_feed": bool(profile.share_activity_feed),
            "anonymous_pitch_telemetry": bool(profile.anonymous_pitch_telemetry),
            "totp_enabled": bool(profile.totp_enabled) if is_owner else False,
            "updated_at": profile.updated_at.isoformat() if profile.updated_at else None,
        },
        "stats": {
            "total_sessions": total_sessions,
            "avg_stability": avg_stability,
            "avg_accuracy": avg_accuracy,
            "current_streak_days": current_streak,
            "longest_streak_days": longest_streak,
            "total_xp": total_xp,
            "vocal_level": vocal_level,
            "level_badge": level_badge,
            "resonance_balance": {"chest_pct": chest_pct, "head_pct": head_pct},
            "cloud_storage_bytes": cloud_storage_bytes,
            "cloud_storage_quota_bytes": quota_bytes,
            "active_sessions_count": active_sessions_count,
            "free_tier_remaining_takes": max(0, 3 - total_sessions) if (user.tier or "free").lower() == "free" else None,
            "free_tier_max_takes": 3 if (user.tier or "free").lower() == "free" else None,
        },
        "featured_recordings": featured_recordings,
        "activity_heatmap": {
            "year": current_year,
            "daily_counts": daily_counts,
            "total_year_sessions": total_year_sessions,
            "last_session_summary": last_session_summary,
            "hidden_by_privacy": hidden_heatmap,
        },
        "achievements": achievements,
    }


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return build_full_profile_payload(user, db, is_owner=True)


@router.get("/public/{identifier}")
def get_public_profile(
    identifier: str,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    clean_id = identifier.strip().lstrip("@").lower()
    target_user: Optional[User] = None

    profile_match = db.query(VocalProfile).filter(VocalProfile.username == clean_id).first()
    if profile_match:
        target_user = db.query(User).filter(User.id == profile_match.user_id).first()
    elif clean_id.isdigit():
        target_user = db.query(User).filter(User.id == int(clean_id)).first()

    if not target_user or target_user.is_suspended:
        raise HTTPException(status_code=404, detail="Profil vokalis tidak ditemukan.")

    profile = ensure_profile_exists(target_user, db)
    is_owner = bool(viewer and viewer.id == target_user.id)
    if not profile.is_public_profile and not is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PRIVATE_PROFILE: Profil vokalis ini diatur sebagai privat oleh pemiliknya.",
        )

    return build_full_profile_payload(target_user, db, is_owner=is_owner)


@router.put("/profile")
def update_profile(body: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ensure_profile_exists(user, db)

    if body.name is not None and body.name.strip():
        user.name = body.name.strip()

    if body.username is not None:
        clean_handle = re.sub(r"[^a-z0-9._-]", "", body.username.strip().lstrip("@").lower())
        if len(clean_handle) < 2:
            raise HTTPException(status_code=400, detail="Username minimal 2 karakter (huruf kecil, angka, titik, garis bawah, atau strip).")
        conflict = db.query(VocalProfile).filter(
            VocalProfile.username == clean_handle,
            VocalProfile.user_id != user.id,
        ).first()
        if conflict:
            raise HTTPException(status_code=400, detail=f"Username @{clean_handle} sudah digunakan oleh vokalis lain.")
        profile.username = clean_handle

    if body.institution is not None:
        profile.institution = body.institution.strip()
    if body.bio is not None:
        profile.bio = body.bio.strip()

    lowest_candidate = body.lowest_note
    highest_candidate = body.highest_note
    if (not lowest_candidate or not highest_candidate) and body.vocal_range:
        parts = re.split(r"[-–—]|hingga|to", body.vocal_range)
        if len(parts) >= 2:
            lowest_candidate = lowest_candidate or parts[0].strip()
            highest_candidate = highest_candidate or parts[1].strip()

    if lowest_candidate is not None:
        profile.lowest_note = lowest_candidate.strip()
    if highest_candidate is not None:
        profile.highest_note = highest_candidate.strip()

    voice_type_candidate = body.voice_type or body.vocal_type
    if voice_type_candidate is not None:
        profile.voice_type = voice_type_candidate.strip()

    if body.favorite_genre is not None:
        profile.favorite_genre = body.favorite_genre.strip()
    if body.avatar_url is not None:
        profile.avatar_url = body.avatar_url

    # Recompute semitones if notes are valid
    low_m = note_to_midi(profile.lowest_note) if profile.lowest_note else None
    high_m = note_to_midi(profile.highest_note) if profile.highest_note else None
    if low_m is not None and high_m is not None and high_m >= low_m:
        profile.vocal_range_semitones = float(high_m - low_m)

    if body.tuning_standard_hz is not None:
        profile.tuning_standard_hz = body.tuning_standard_hz
    if body.input_device_label is not None:
        profile.input_device_label = body.input_device_label.strip()
    if body.output_device_label is not None:
        profile.output_device_label = body.output_device_label.strip()
    if body.preferred_sample_rate is not None:
        profile.preferred_sample_rate = body.preferred_sample_rate
    if body.preferred_buffer_size is not None:
        profile.preferred_buffer_size = body.preferred_buffer_size
    if body.daily_goal_minutes is not None:
        profile.daily_goal_minutes = body.daily_goal_minutes
    if body.reminder_time is not None:
        profile.reminder_time = body.reminder_time.strip()
    if body.is_public_profile is not None:
        profile.is_public_profile = body.is_public_profile
    if body.share_activity_feed is not None:
        profile.share_activity_feed = body.share_activity_feed
    if body.anonymous_pitch_telemetry is not None:
        profile.anonymous_pitch_telemetry = body.anonymous_pitch_telemetry

    now_utc = datetime.now(timezone.utc)
    profile.updated_at = now_utc
    user.updated_at = now_utc
    db.commit()
    db.refresh(user)
    db.refresh(profile)

    return build_full_profile_payload(user, db, is_owner=True)


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = ensure_profile_exists(user, db)
    content = await file.read()
    if len(content) > MAX_AVATAR_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Ukuran foto melebihi batas maksimal 5 MB.",
        )

    ext = None
    media_type = "image/png"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = "png"
        media_type = "image/png"
    elif content.startswith(b"\xff\xd8\xff"):
        ext = "jpg"
        media_type = "image/jpeg"
    elif len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        ext = "webp"
        media_type = "image/webp"

    if not ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Format gambar tidak valid. Gunakan PNG, JPG, atau WebP asli.",
        )

    os.makedirs(AVATARS_DIR, exist_ok=True)
    # Remove previous local avatar if present
    if profile.avatar_url and "/avatars/" in profile.avatar_url:
        old_path = os.path.join(AVATARS_DIR, os.path.basename(profile.avatar_url))
        if os.path.isfile(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass

    filename = f"avatar_{user.id}_{uuid.uuid4().hex[:8]}.{ext}"
    try:
        with open(os.path.join(AVATARS_DIR, filename), "wb") as f_out:
            f_out.write(content)
    except OSError:
        pass

    profile.avatar_url = f"/api/v1/user/avatars/{filename}"
    profile.avatar_data = base64.b64encode(content).decode("ascii")
    profile.avatar_mime = media_type
    profile.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {"avatar_url": profile.avatar_url}


@router.delete("/avatar")
def delete_avatar(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ensure_profile_exists(user, db)
    if profile.avatar_url and "/avatars/" in profile.avatar_url:
        old_path = os.path.join(AVATARS_DIR, os.path.basename(profile.avatar_url))
        if os.path.isfile(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass
    profile.avatar_url = None
    profile.avatar_data = None
    profile.avatar_mime = None
    profile.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"avatar_url": None}


@router.get("/avatars/{filename}")
def serve_avatar(filename: str, db: Session = Depends(get_db)):
    safe_name = os.path.basename(filename)
    file_path = os.path.join(AVATARS_DIR, safe_name)
    media_type = "image/png"
    if safe_name.endswith(".jpg") or safe_name.endswith(".jpeg"):
        media_type = "image/jpeg"
    elif safe_name.endswith(".webp"):
        media_type = "image/webp"

    cache_headers = {"Cache-Control": "public, max-age=86400"}

    if os.path.isfile(file_path):
        return FileResponse(file_path, media_type=media_type, headers=cache_headers)

    # Fallback to persistent DB storage when ephemeral container disk (e.g. Render) is reset
    expected_url = f"/api/v1/user/avatars/{safe_name}"
    profile = (
        db.query(VocalProfile)
        .filter(VocalProfile.avatar_url == expected_url, VocalProfile.avatar_data.isnot(None))
        .first()
    )
    if profile and profile.avatar_data:
        try:
            raw_bytes = base64.b64decode(profile.avatar_data)
            # Re-hydrate local disk cache (best effort)
            try:
                os.makedirs(AVATARS_DIR, exist_ok=True)
                with open(file_path, "wb") as f_out:
                    f_out.write(raw_bytes)
            except OSError:
                pass
            return Response(
                content=raw_bytes,
                media_type=profile.avatar_mime or media_type,
                headers=cache_headers,
            )
        except Exception:
            pass

    raise HTTPException(status_code=404, detail="Avatar tidak ditemukan.")


@router.post("/change-password")
def change_password(
    body: ChangePasswordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kata sandi saat ini tidak sesuai.",
        )

    user.password_hash = hash_password(body.new_password)
    user.updated_at = datetime.now(timezone.utc)
    # Revoke all active refresh tokens for the user
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id,
        RefreshToken.revoked == False,
    ).update({"revoked": True})
    db.add(AuditLog(
        actor_id=user.id,
        target_entity="user",
        target_id=str(user.id),
        action="PASSWORD_CHANGE",
        reason="User updated password via Studio Settings",
    ))
    db.commit()
    return {"status": "ok", "message": "Kata sandi berhasil diperbarui. Semua sesi aktif telah dicabut untuk keamanan."}


@router.post("/2fa/setup")
def setup_2fa(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ensure_profile_exists(user, db)
    secret = base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")
    profile.totp_secret = secret
    profile.totp_enabled = False
    profile.updated_at = datetime.now(timezone.utc)
    db.commit()

    account_label = urllib.parse.quote(user.email)
    otpauth_url = (
        f"otpauth://totp/VocalSense%20AI:{account_label}"
        f"?secret={secret}&issuer=VocalSense%20AI&algorithm=SHA1&digits=6&period=30"
    )
    return {
        "secret": secret,
        "otpauth_url": otpauth_url,
        "totp_enabled": False,
    }


@router.post("/2fa/verify")
def verify_2fa(body: TotpVerifyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ensure_profile_exists(user, db)
    if not profile.totp_secret:
        raise HTTPException(status_code=400, detail="Konfigurasi 2FA belum dimulai.")

    if not verify_totp_code(profile.totp_secret, body.code):
        raise HTTPException(status_code=400, detail="Kode 6 digit Authenticator tidak cocok atau kedaluwarsa.")

    profile.totp_enabled = True
    codes: List[str] = []
    if profile.backup_codes_json:
        try:
            existing = json.loads(profile.backup_codes_json)
            if isinstance(existing, list) and existing:
                codes = existing
        except Exception:
            codes = []

    if not codes:
        codes = [f"{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}" for _ in range(8)]
        profile.backup_codes_json = json.dumps(codes)

    profile.updated_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        actor_id=user.id,
        target_entity="user",
        target_id=str(user.id),
        action="2FA_ENABLED",
        reason="User activated TOTP 2FA",
    ))
    db.commit()

    return {"totp_enabled": True, "backup_codes": codes}


@router.post("/2fa/disable")
def disable_2fa(body: TotpVerifyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ensure_profile_exists(user, db)
    if not profile.totp_enabled:
        return {"totp_enabled": False}

    valid = verify_totp_code(profile.totp_secret, body.code) or consume_backup_code(profile, body.code)
    if not valid:
        raise HTTPException(status_code=400, detail="Kode 2FA atau kode cadangan tidak valid.")

    profile.totp_enabled = False
    profile.totp_secret = None
    profile.backup_codes_json = None
    profile.updated_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        actor_id=user.id,
        target_entity="user",
        target_id=str(user.id),
        action="2FA_DISABLED",
        reason="User disabled TOTP 2FA",
    ))
    db.commit()

    return {"totp_enabled": False}


@router.get("/2fa/backup-codes")
def get_backup_codes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ensure_profile_exists(user, db)
    if not profile.totp_enabled:
        raise HTTPException(status_code=400, detail="Aktifkan Autentikasi 2FA terlebih dahulu.")
    try:
        codes = json.loads(profile.backup_codes_json or "[]")
    except Exception:
        codes = []
    return {"backup_codes": codes}


@router.post("/2fa/backup-codes/regenerate")
def regenerate_backup_codes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ensure_profile_exists(user, db)
    if not profile.totp_enabled:
        raise HTTPException(status_code=400, detail="Aktifkan Autentikasi 2FA terlebih dahulu.")
    codes = [f"{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}" for _ in range(8)]
    profile.backup_codes_json = json.dumps(codes)
    profile.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"backup_codes": codes}
