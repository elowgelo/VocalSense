import html
import json
import uuid
import os
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Response, Request, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from models import User, VocalProfile, Report, GlobalSystemConfig, AuditLog
from schemas import (
    TunerCalibrateIn, VocalRangeIn, ReportIn, ReportCompareIn
)
from security import get_current_user, get_optional_user, decode_access_token
from rate_limiter import limiter
from dsp import (
    classify_fach, validate_audio_magic_bytes, compute_vocal_pillars,
    generate_midi_file, note_to_midi, midi_to_note_name, extract_vocal_anomalies,
    decode_audio_bytes, analyze_audio_signal,
)
from config import TIER_DURATION_LIMITS, TIER_DAILY_LIMITS, MAX_AUDIO_SIZE_BYTES, FREE_TIER_MAX_TOTAL_TAKES

router = APIRouter(tags=["Vocal Analytics & Tools"])


def get_system_config(db: Session) -> GlobalSystemConfig:
    cfg = db.query(GlobalSystemConfig).first()
    if not cfg:
        cfg = GlobalSystemConfig(
            pitch_tolerance_cents=20.0,
            free_tier_duration_limit=60.0,
            free_tier_daily_drills=5,
            fft_window_size=2048,
            dsp_algorithm="YIN_v2.4",
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def check_tier_quota(user: User, duration_seconds: Optional[float], db: Session):
    cfg = get_system_config(db)
    user_tier = user.tier.lower()

    # 1. Duration check
    if duration_seconds is not None:
        if user_tier == "free":
            max_dur = cfg.free_tier_duration_limit or 60.0
            if duration_seconds > max_dur + 0.5:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"QUOTA_EXCEEDED_TIER_FREE: Durasi rekaman ({duration_seconds:.1f}s) melampaui batas kuota tier Free ({int(max_dur)}s). Upgrade ke Pro Studio untuk durasi 300 detik.",
                )
        elif user_tier == "pro":
            max_dur = 300.0
            if duration_seconds > max_dur + 0.5:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"QUOTA_EXCEEDED_TIER_PRO: Durasi rekaman ({duration_seconds:.1f}s) melampaui batas kuota tier Pro ({int(max_dur)}s). Upgrade ke Conservatory Master untuk durasi 900 detik.",
                )
        elif user_tier == "premium":
            max_dur = 900.0
            if duration_seconds > max_dur + 0.5:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"QUOTA_EXCEEDED_TIER_PREMIUM: Durasi rekaman ({duration_seconds:.1f}s) melampaui batas kuota tier Premium ({int(max_dur)}s).",
                )

    # 2. Anti-Abuse Free Tier Quota: Total max 3 takes & daily limit
    if user_tier == "free":
        # Check lifetime trial takes (max 3 takes total)
        total_reports_count = db.query(Report).filter(Report.user_id == user.id).count()
        max_total = FREE_TIER_MAX_TOTAL_TAKES or 3
        if total_reports_count >= max_total:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"QUOTA_EXCEEDED_TIER_FREE: Batas Free Trial ({max_total}x rekaman & simpan) telah habis. Upgrade ke Pro Studio untuk melanjutkan rekaman vokal dan evaluasi tanpa batas.",
            )

        daily_limit = cfg.free_tier_daily_drills or 3
        since_time = datetime.now(timezone.utc) - timedelta(hours=24)
        count_24h = db.query(Report).filter(
            Report.user_id == user.id,
            Report.created_at >= since_time,
        ).count()
        if count_24h >= daily_limit:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"DAILY_EVALUATION_LIMIT_EXCEEDED: Batas {daily_limit} evaluasi harian tier Free telah tercapai. Upgrade ke Pro Vokal untuk evaluasi tanpa batas.",
            )


# FR-006 Digital Chromatic Tuner Calibration
@router.post("/audio/tuner-calibrate")
def tuner_calibrate(body: Optional[TunerCalibrateIn] = None, db: Session = Depends(get_db)):
    cfg = get_system_config(db)
    noise_floor = body.noise_floor_db if body else -50.0
    sensitivity = body.sensitivity if body else 1.0
    # Compute optimal gate threshold
    gate_threshold = round(max(-60.0, min(-20.0, noise_floor + 12.0)), 1)
    return {
        "status": "calibrated",
        "ambient_noise_floor_db": noise_floor,
        "gate_threshold_db": gate_threshold,
        "sensitivity": sensitivity,
        "fft_size": cfg.fft_window_size,
        "hop_size": getattr(cfg, "hop_size", 512) or 512,
        "dsp_algorithm": cfg.dsp_algorithm,
        "pitch_tolerance_cents": cfg.pitch_tolerance_cents,
        "recommended_window": "Hann",
    }


# FR-007 Vocal Range Finder Test & Fach Classification
@router.post("/vocal-range/test")
def vocal_range_test(
    body: VocalRangeIn,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    result = classify_fach(body.lowest_note, body.highest_note)

    if user:
        profile = user.profile
        if not profile:
            profile = VocalProfile(user_id=user.id)
            db.add(profile)
        profile.lowest_note = result["lowest_note"]
        profile.highest_note = result["highest_note"]
        profile.vocal_range_semitones = float(result["range_semitones"])
        profile.voice_type = result["voice_type"]
        profile.stability_score = 90.0
        profile.updated_at = datetime.now(timezone.utc)
        db.commit()

    return result


_MIME_EXT_MAP = {
    "audio/wav": ".wav",
    "audio/mpeg": ".mp3",
    "audio/webm": ".webm",
    "audio/ogg": ".ogg",
    "audio/mp4": ".m4a",
}


def _safe_delete_take_file(audio_url: Optional[str]):
    if not audio_url or "/voice/audio/" not in audio_url:
        return
    fname = os.path.basename(audio_url.rsplit("/", 1)[-1])
    if not fname:
        return
    upload_dir = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "uploads", "takes"))
    target = os.path.realpath(os.path.join(upload_dir, fname))
    if target.startswith(upload_dir + os.sep) and os.path.isfile(target):
        try:
            os.remove(target)
        except OSError:
            pass


# FR-009 & FR-011 Voice Analyze Singing (Real Server-Side Audio DSP)
@router.post("/voice/analyze-singing")
@limiter.limit("10/minute")
async def analyze_singing(
    request: Request,
    file: Optional[UploadFile] = File(None),
    song_title: Optional[str] = Form("Sesi Vokal Studio"),
    duration_seconds: Optional[float] = Form(None),
    notes_json: Optional[str] = Form(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cfg = get_system_config(db)
    profile = db.query(VocalProfile).filter(VocalProfile.user_id == user.id).first()
    tuning_hz = float(profile.tuning_standard_hz) if (profile and profile.tuning_standard_hz) else 440.0

    # Parse optional client-captured notes (fallback only when no audio file is uploaded)
    client_notes = None
    if notes_json:
        try:
            parsed_notes = json.loads(notes_json)
            if isinstance(parsed_notes, list) and parsed_notes:
                client_notes = parsed_notes
        except Exception:
            client_notes = None

    if file:
        audio_bytes = await file.read()
        if len(audio_bytes) > MAX_AUDIO_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Ukuran audio ({len(audio_bytes) / (1024*1024):.1f}MB) melampaui batas maksimal 25MB.",
            )
        is_valid, mime_or_err = validate_audio_magic_bytes(audio_bytes, file.filename or "")
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=mime_or_err,
            )

        try:
            samples, orig_sr, decoded_dur = await run_in_threadpool(
                decode_audio_bytes,
                audio_bytes,
                file.filename or "",
                22050,
            )
        except ValueError as dec_err:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(dec_err))
        except RuntimeError as rt_err:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(rt_err))

        dur = round(decoded_dur, 2) if decoded_dur > 0 else (duration_seconds or 0.0)
        # Enforce tier quota BEFORE persisting audio to disk
        check_tier_quota(user, dur, db)

        ext = _MIME_EXT_MAP.get(mime_or_err, ".webm")
        upload_dir = os.path.join(os.path.dirname(__file__), "..", "uploads", "takes")
        os.makedirs(upload_dir, exist_ok=True)
        take_filename = f"take_u{user.id}_{uuid.uuid4().hex[:12]}{ext}"
        file_path = os.path.join(upload_dir, take_filename)
        with open(file_path, "wb") as f_out:
            f_out.write(audio_bytes)
        audio_url = f"/api/v1/voice/audio/{take_filename}"

        dsp_res = await run_in_threadpool(
            analyze_audio_signal,
            samples=samples,
            analysis_sr=22050,
            orig_sr=orig_sr,
            tolerance_cents=float(cfg.pitch_tolerance_cents or 20.0),
            tuning_hz=tuning_hz,
            fft_window_size=int(cfg.fft_window_size or 2048),
            hop_size=int(cfg.hop_size or 512),
        )

        return {
            "song_title": song_title,
            "duration_seconds": dsp_res["duration_seconds"],
            "sample_rate": dsp_res["sample_rate"],
            "avg_pitch_cents": dsp_res["avg_pitch_cents"],
            "notes_detected": dsp_res["notes_detected"],
            "voiced_detected": dsp_res["voiced_detected"],
            "dsp_algorithm": cfg.dsp_algorithm,
            "pitch_tolerance_cents": cfg.pitch_tolerance_cents,
            "metrics": dsp_res["metrics"],
            "piano_roll": dsp_res["piano_roll"],
            "anomalies": dsp_res["anomalies"],
            "recommendations": dsp_res["recommendations"],
            "acoustic_meta": dsp_res["acoustic_meta"],
            "audio_url": audio_url,
        }

    # No audio file uploaded: evaluate strictly from client_notes (0.0 if empty)
    dur = duration_seconds if duration_seconds is not None else 0.0
    check_tier_quota(user, dur, db)

    pillars = compute_vocal_pillars(dur, client_notes, float(cfg.pitch_tolerance_cents or 20.0))
    if client_notes:
        piano_roll = client_notes
        anomalies = extract_vocal_anomalies(client_notes, float(cfg.pitch_tolerance_cents or 20.0))
        avg_cents = round(
            sum(abs(float(n.get("cents", 0.0))) for n in client_notes) / max(1, len(client_notes)),
            1,
        )
        notes_detected_str = ", ".join(
            dict.fromkeys(str(n.get("note", "")) for n in client_notes[:16] if n.get("note"))
        )
        recommendations = (
            [
                {
                    "title": "Latihan Kestabilan Intonasi",
                    "description": f"Fokus pada ketepatan nada target (rata-rata deviasi ±{avg_cents:.1f} sen).",
                }
            ]
            if anomalies
            else [
                {
                    "title": "Pertahankan Konsistensi Vokal",
                    "description": "Intonasi nada berada dalam batas toleransi presisi.",
                }
            ]
        )
        voiced_detected = True
    else:
        piano_roll = []
        anomalies = []
        avg_cents = 0.0
        notes_detected_str = ""
        recommendations = [
            {
                "title": "Sinyal Vokal Tidak Terdeteksi",
                "description": "Tidak ada data nada atau berkas audio yang dikirim untuk dianalisis.",
            }
        ]
        voiced_detected = False

    return {
        "song_title": song_title,
        "duration_seconds": dur,
        "sample_rate": 44100,
        "avg_pitch_cents": avg_cents,
        "notes_detected": notes_detected_str,
        "voiced_detected": voiced_detected,
        "dsp_algorithm": cfg.dsp_algorithm,
        "pitch_tolerance_cents": cfg.pitch_tolerance_cents,
        "metrics": pillars,
        "piano_roll": piano_roll,
        "anomalies": anomalies,
        "recommendations": recommendations,
        "acoustic_meta": {
            "voiced_detected": voiced_detected,
            "avg_pitch_cents": avg_cents,
            "waveform_peaks": [],
        },
        "audio_url": None,
    }


# Audio File Streaming Endpoint for Diagnostic Playback (Authenticated + Owner-Scoped + Path-Traversal Safe)
@router.get("/voice/audio/{filename}")
def get_recorded_audio(
    filename: str,
    request: Request,
    token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename or ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Nama berkas audio tidak valid.")

    # Extract Bearer token from Authorization header or ?token= query param (for HTML5 <audio> playback)
    auth_header = request.headers.get("authorization") or ""
    bearer_token = None
    if auth_header.startswith("Bearer "):
        bearer_token = auth_header.split(" ", 1)[1].strip()
    elif token:
        bearer_token = token.strip()

    if not bearer_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autentikasi diperlukan untuk mengakses rekaman audio pribadi.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(bearer_token)
    try:
        user_id = int(payload.get("sub", ""))
    except (TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token tidak valid.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.is_suspended:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Pengguna tidak aktif.")

    # Verify ownership: owner filename prefix, Report ownership, or SUPERADMIN/ADMIN
    is_admin = (user.role or "").upper() in ("SUPERADMIN", "ADMIN")
    is_owner_prefix = safe_name.startswith(f"take_u{user.id}_")
    is_owner_report = False
    if not is_admin and not is_owner_prefix:
        is_owner_report = db.query(Report.id).filter(
            Report.user_id == user.id,
            Report.audio_url.endswith(safe_name),
        ).first() is not None

    if not (is_admin or is_owner_prefix or is_owner_report):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses ditolak: Anda tidak memiliki izin untuk mengakses berkas audio ini.",
        )

    upload_dir = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "uploads", "takes"))
    file_path = os.path.realpath(os.path.join(upload_dir, safe_name))
    if not file_path.startswith(upload_dir + os.sep) or not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File audio take tidak ditemukan.")

    lower = safe_name.lower()
    media_type = "audio/webm"
    if lower.endswith(".ogg"):
        media_type = "audio/ogg"
    elif lower.endswith(".wav"):
        media_type = "audio/wav"
    elif lower.endswith(".mp3"):
        media_type = "audio/mpeg"
    elif lower.endswith(".m4a"):
        media_type = "audio/mp4"
    return FileResponse(file_path, media_type=media_type, headers={"Cache-Control": "private, max-age=3600"})


# FR-014 Store Vocal Diagnostic Report
@router.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(body: ReportIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    check_tier_quota(user, body.duration_seconds, db)

    cfg = get_system_config(db)
    anomalies_val = body.anomalies
    if (not anomalies_val or anomalies_val in ("[]", "null")) and body.piano_roll_data:
        try:
            pr_notes = json.loads(body.piano_roll_data)
            if isinstance(pr_notes, list) and pr_notes:
                extracted = extract_vocal_anomalies(pr_notes, cfg.pitch_tolerance_cents)
                anomalies_val = json.dumps(extracted)
        except Exception:
            pass

    report = Report(
        user_id=user.id,
        song_title=body.song_title or "Sesi Rekaman Vokal",
        overall_score=float(body.overall_score) if body.overall_score is not None else 0.0,
        pitch_accuracy=float(body.pitch_accuracy) if body.pitch_accuracy is not None else 0.0,
        stability=float(body.stability) if body.stability is not None else 0.0,
        vibrato=float(body.vibrato) if body.vibrato is not None else 0.0,
        resonance=float(body.resonance) if body.resonance is not None else 0.0,
        breath_support=float(body.breath_support) if body.breath_support is not None else 0.0,
        duration_seconds=float(body.duration_seconds) if body.duration_seconds is not None else 0.0,
        sample_rate=int(body.sample_rate) if body.sample_rate is not None else 44100,
        avg_pitch_cents=float(body.avg_pitch_cents) if body.avg_pitch_cents is not None else 0.0,
        notes_detected=body.notes_detected if body.notes_detected is not None else "",
        anomalies=anomalies_val or json.dumps([]),
        piano_roll_data=body.piano_roll_data,
        recommendations=body.recommendations,
        acoustic_meta=body.acoustic_meta,
        audio_url=body.audio_url,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "id": report.id,
        "created_at": report.created_at.isoformat(),
        "overall_score": report.overall_score,
        "pitch_accuracy": report.pitch_accuracy,
        "stability": report.stability,
        "vibrato": report.vibrato,
        "resonance": report.resonance,
        "breath_support": report.breath_support,
        "duration_seconds": report.duration_seconds,
        "sample_rate": report.sample_rate,
        "avg_pitch_cents": report.avg_pitch_cents,
        "notes_detected": report.notes_detected,
        "acoustic_meta": report.acoustic_meta,
        "audio_url": report.audio_url,
    }


# FR-012 & FR-014 List Reports History
@router.get("/reports")
@router.get("/reports/history")
def list_reports(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reports = db.query(Report).filter(Report.user_id == user.id).order_by(Report.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "song_title": r.song_title,
            "overall_score": r.overall_score,
            "pitch_accuracy": r.pitch_accuracy,
            "stability": r.stability,
            "vibrato": r.vibrato,
            "resonance": r.resonance,
            "breath_support": r.breath_support if r.breath_support is not None else 0.0,
            "duration_seconds": r.duration_seconds,
            "sample_rate": r.sample_rate or 44100,
            "avg_pitch_cents": r.avg_pitch_cents,
            "notes_detected": r.notes_detected,
            "anomalies": r.anomalies,
            "piano_roll_data": r.piano_roll_data,
            "recommendations": r.recommendations,
            "acoustic_meta": r.acoustic_meta,
            "audio_url": r.audio_url,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]


# FR-016 Side-by-Side Session Comparison
@router.post("/reports/compare")
def compare_reports(body: ReportCompareIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rep_a = db.query(Report).filter(Report.id == body.session_id_a).first()
    rep_b = db.query(Report).filter(Report.id == body.session_id_b).first()

    if not rep_a or not rep_b:
        raise HTTPException(status_code=404, detail="Salah satu sesi rekaman tidak ditemukan.")
    if (rep_a.user_id != user.id or rep_b.user_id != user.id) and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(status_code=403, detail="Akses ditolak. Anda hanya dapat membandingkan rapor milik Anda sendiri.")

    delta_overall = round((rep_b.overall_score or 0.0) - (rep_a.overall_score or 0.0), 1)
    delta_accuracy = round((rep_b.pitch_accuracy or 0.0) - (rep_a.pitch_accuracy or 0.0), 1)
    delta_stability = round((rep_b.stability or 0.0) - (rep_a.stability or 0.0), 1)
    delta_vibrato = round((rep_b.vibrato or 0.0) - (rep_a.vibrato or 0.0), 1)
    delta_resonance = round((rep_b.resonance or 0.0) - (rep_a.resonance or 0.0), 1)
    delta_breath = round((rep_b.breath_support or 0.0) - (rep_a.breath_support or 0.0), 1)
    delta_cents = round(abs(rep_b.avg_pitch_cents or 0.0) - abs(rep_a.avg_pitch_cents or 0.0), 2)

    return {
        "session_a": {
            "id": rep_a.id,
            "title": rep_a.song_title or "Kalibrasi Baseline Awal",
            "score": rep_a.overall_score or 0.0,
            "pitch_accuracy": rep_a.pitch_accuracy or 0.0,
            "stability": rep_a.stability or 0.0,
            "vibrato": rep_a.vibrato or 0.0,
            "resonance": rep_a.resonance or 0.0,
            "breath_support": rep_a.breath_support or 0.0,
            "duration_seconds": rep_a.duration_seconds or 24.85,
            "sample_rate": rep_a.sample_rate or 44100,
            "avg_pitch_cents": rep_a.avg_pitch_cents or 0.0,
            "notes_detected": rep_a.notes_detected or "C3, E3, G3, C4",
            "piano_roll_data": rep_a.piano_roll_data,
            "audio_url": rep_a.audio_url,
            "anomalies": rep_a.anomalies,
            "recommendations": rep_a.recommendations,
            "created_at": rep_a.created_at.isoformat() if rep_a.created_at else "",
        },
        "session_b": {
            "id": rep_b.id,
            "title": rep_b.song_title or "Sesi Vokal Studio",
            "score": rep_b.overall_score or 0.0,
            "pitch_accuracy": rep_b.pitch_accuracy or 0.0,
            "stability": rep_b.stability or 0.0,
            "vibrato": rep_b.vibrato or 0.0,
            "resonance": rep_b.resonance or 0.0,
            "breath_support": rep_b.breath_support or 0.0,
            "duration_seconds": rep_b.duration_seconds or 24.85,
            "sample_rate": rep_b.sample_rate or 44100,
            "avg_pitch_cents": rep_b.avg_pitch_cents or 0.0,
            "notes_detected": rep_b.notes_detected or "C3, G3, A4",
            "piano_roll_data": rep_b.piano_roll_data,
            "audio_url": rep_b.audio_url,
            "anomalies": rep_b.anomalies,
            "recommendations": rep_b.recommendations,
            "created_at": rep_b.created_at.isoformat() if rep_b.created_at else "",
        },
        "delta": {
            "overall_score": delta_overall,
            "pitch_accuracy": delta_accuracy,
            "stability": delta_stability,
            "vibrato": delta_vibrato,
            "resonance": delta_resonance,
            "breath_support": delta_breath,
            "avg_pitch_cents": delta_cents,
            "verdict": "Peningkatan Positif (+)" if delta_overall >= 0 else "Perlu Pengulangan Latihan (-)",
        },
    }


@router.get("/reports/compare")
def compare_reports_get(
    a: int,
    b: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    body = ReportCompareIn(session_id_a=a, session_id_b=b)
    return compare_reports(body, user, db)


# FR-012 Single Report Details (Strict Private Access)
@router.get("/reports/{report_id}")
def get_report_detail(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Laporan vokal tidak ditemukan.")
    if report.user_id != user.id and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(status_code=403, detail="Akses ditolak. Anda hanya dapat melihat rapor vokal milik Anda sendiri.")

    return {
        "id": report.id,
        "song_title": report.song_title,
        "overall_score": report.overall_score,
        "pitch_accuracy": report.pitch_accuracy,
        "stability": report.stability,
        "vibrato": report.vibrato,
        "resonance": report.resonance,
        "breath_support": report.breath_support,
        "duration_seconds": report.duration_seconds,
        "sample_rate": report.sample_rate or 44100,
        "avg_pitch_cents": report.avg_pitch_cents,
        "notes_detected": report.notes_detected,
        "anomalies": report.anomalies,
        "piano_roll_data": report.piano_roll_data,
        "recommendations": report.recommendations,
        "acoustic_meta": report.acoustic_meta,
        "audio_url": report.audio_url,
        "created_at": report.created_at.isoformat() if report.created_at else None,
    }


@router.delete("/reports")
@router.delete("/reports/history")
def clear_reports_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_reports = db.query(Report).filter(Report.user_id == user.id).all()
    for rep in user_reports:
        _safe_delete_take_file(rep.audio_url)
    deleted_count = db.query(Report).filter(Report.user_id == user.id).delete()
    db.commit()
    return {
        "status": "ok",
        "message": "Riwayat laporan berhasil dihapus.",
        "deleted_count": deleted_count,
    }


@router.delete("/reports/{report_id}")
def delete_single_report(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
    if report.user_id != user.id and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(status_code=403, detail="Akses ditolak.")

    _safe_delete_take_file(report.audio_url)
    db.delete(report)
    db.commit()
    return {"status": "ok", "message": f"Laporan #{report_id} berhasil dihapus."}



# FR-015 PDF Vocal Diagnostic Report & Certificate
@router.get("/reports/{report_id}/pdf")
def get_report_pdf(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Laporan vokal tidak ditemukan.")
    if report.user_id != user.id and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(status_code=403, detail="Akses ditolak.")

    safe_name = html.escape(user.name or "Vokalis")
    safe_email = html.escape(user.email or "")
    safe_dur = float(report.duration_seconds or 0.0)

    # Generate official print-ready HTML / Certificate format
    html_content = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<title>VocalSense AI - Sertifikat & Rapor Vokal #{report.id}</title>
<style>
  body {{ font-family: 'Poppins', sans-serif; background: #0E0E0D; color: #FFFFFF; padding: 40px; margin: 0; }}
  .cert-box {{ border: 2px solid #D5FF40; border-radius: 12px; padding: 32px; background: #141413; max-width: 800px; margin: 0 auto; }}
  .title {{ color: #D5FF40; font-size: 24px; font-weight: 700; margin-bottom: 8px; }}
  .subtitle {{ color: #C4C7BA; font-size: 13px; margin-bottom: 24px; }}
  .score-badge {{ background: #1A2204; border: 1px solid #3E520A; color: #D5FF40; padding: 12px 24px; border-radius: 8px; font-size: 28px; font-weight: 700; display: inline-block; font-variant-numeric: tabular-nums; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin: 24px 0; }}
  .pillar {{ background: #0E0E0D; border: 1px solid #1F1F1D; border-radius: 8px; padding: 16px; text-align: center; }}
  .pillar-name {{ font-size: 11px; color: #6E7179; margin-bottom: 4px; }}
  .pillar-val {{ font-size: 18px; font-weight: 600; color: #FFFFFF; font-variant-numeric: tabular-nums; }}
  .meta {{ color: #6E7179; font-size: 11px; margin-top: 32px; border-top: 1px solid #1F1F1D; padding-top: 16px; }}
</style>
</head>
<body>
  <div class="cert-box">
    <div class="title">VocalSense AI - Laporan Resmi Evaluasi Vokal</div>
    <div class="subtitle">ID Transkrip: VS-EVAL-{report.id}, Penyanyi: {safe_name} ({safe_email})</div>
    
    <div>
      <div class="score-badge">Skor Akurasi: {report.overall_score}%</div>
    </div>

    <div class="grid">
      <div class="pillar"><div class="pillar-name">Akurasi Nada</div><div class="pillar-val">{report.pitch_accuracy}%</div></div>
      <div class="pillar"><div class="pillar-name">Stabilitas Nada</div><div class="pillar-val">{report.stability}%</div></div>
      <div class="pillar"><div class="pillar-name">Kontrol Vibrato</div><div class="pillar-val">{report.vibrato}%</div></div>
      <div class="pillar"><div class="pillar-name">Resonansi</div><div class="pillar-val">{report.resonance}%</div></div>
      <div class="pillar"><div class="pillar-name">Dukungan Napas</div><div class="pillar-val">{report.breath_support}%</div></div>
      <div class="pillar"><div class="pillar-name">Durasi Rekaman</div><div class="pillar-val">{safe_dur:.1f}s</div></div>
    </div>

    <div class="meta">
      Diverifikasi oleh VocalSense DSP Engine YIN v2.4, dicetak pada {datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")}
    </div>
  </div>
</body>
</html>
"""
    return HTMLResponse(content=html_content, status_code=200)


# Premium Konservatori MIDI Export Capability
@router.get("/reports/{report_id}/midi")
def get_report_midi(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.tier.lower() != "premium" and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="TIER_FEATURE_RESTRICTED: Ekspor MIDI hanya tersedia untuk paket Premium Konservatori.",
        )

    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
    if report.user_id != user.id and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(status_code=403, detail="Akses ditolak. Anda hanya dapat mengekspor MIDI milik Anda sendiri.")

    notes_data = []
    if report.piano_roll_data:
        try:
            parsed = json.loads(report.piano_roll_data)
            if isinstance(parsed, list):
                notes_data = parsed
        except Exception:
            pass

    midi_bytes = generate_midi_file(notes_data)
    return Response(
        content=midi_bytes,
        media_type="audio/midi",
        headers={"Content-Disposition": f'attachment; filename="vocalsense_take_{report.id}.mid"'},
    )


# FR-017 Progress & Range Expansion Map
@router.get("/analytics/vocal-progress")
def vocal_progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reports = db.query(Report).filter(Report.user_id == user.id).order_by(Report.created_at.asc()).all()

    points = [
        {"session_id": r.id, "date": r.created_at.strftime("%d %b"), "score": r.overall_score, "pitch": r.pitch_accuracy}
        for r in reports
    ]

    profile = user.profile
    lowest = profile.lowest_note if profile else "C3"
    highest = profile.highest_note if profile else "A4"

    return {
        "total_sessions": len(reports),
        "lowest_note": lowest,
        "highest_note": highest,
        "semitones_range": profile.vocal_range_semitones if profile else 21.0,
        "voice_type": profile.voice_type if profile else "Tenore Lirico",
        "trend_points": points[-12:],  # Last 12 sessions
        "expansion_map": [
            {"register": "Dada (Chest)", "range": "C3 - E4", "coverage_pct": 100},
            {"register": "Campuran (Passaggio)", "range": "F4 - G#4", "coverage_pct": 85},
            {"register": "Kepala (Head Voice)", "range": "A4 - C5", "coverage_pct": 60},
        ],
    }


def _compute_streak_stats(user: User, db: Session) -> Dict[str, Any]:
    reports = (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.created_at.desc())
        .all()
    )
    sys_cfg = get_system_config(db)

    session_count = len(reports)
    total_duration_seconds = round(sum(float(r.duration_seconds or 0.0) for r in reports), 1)
    total_minutes = max(1, round(total_duration_seconds / 60.0)) if total_duration_seconds > 0 else 0

    unique_dates = sorted(
        {r.created_at.date() for r in reports if r.created_at},
        reverse=True,
    )

    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)

    current_streak = 0
    if unique_dates and (unique_dates[0] == today or unique_dates[0] == yesterday):
        date_set = set(unique_dates)
        cursor = unique_dates[0]
        while cursor in date_set:
            current_streak += 1
            cursor = cursor - timedelta(days=1)

    longest_streak = 0
    if unique_dates:
        asc_dates = sorted(unique_dates)
        run = 1
        longest_streak = 1
        for i in range(1, len(asc_dates)):
            if (asc_dates[i] - asc_dates[i - 1]).days == 1:
                run += 1
                longest_streak = max(longest_streak, run)
            else:
                run = 1

    claim_logs = (
        db.query(AuditLog)
        .filter(
            AuditLog.actor_id == user.id,
            AuditLog.target_entity == "streak_claim",
            AuditLog.action == "DAILY_STREAK_CLAIM",
        )
        .order_by(AuditLog.id.desc())
        .all()
    )
    today_iso = today.isoformat()
    claimed_today = any(log.target_id == today_iso for log in claim_logs)

    daily_reward_xp = 100 + (max(1, current_streak) * 50) if session_count > 0 else 100
    total_xp = (session_count * 50) + (longest_streak * 35) + (len(claim_logs) * 100)

    badges = [
        {"id": "first_note", "name": "Nada Pertama", "unlocked": session_count >= 1},
        {
            "id": "consistent_singer",
            "name": "Penyanyi Konsisten",
            "unlocked": session_count >= 3 or longest_streak >= 3,
        },
        {
            "id": "grade_a",
            "name": "Grade A",
            "unlocked": any((r.overall_score or 0.0) >= 85.0 for r in reports),
        },
        {"id": "streak_7", "name": "Konsistensi 7 Hari", "unlocked": longest_streak >= 7},
        {"id": "virtuoso_14", "name": "Vokal Virtuoso", "unlocked": longest_streak >= 14},
    ]
    unlocked_names = [b["name"] for b in badges if b["unlocked"]]
    unlocked_badges_count = len(unlocked_names)
    unlocked_badges_summary = (
        " & ".join(unlocked_names[:2]) if unlocked_names else "Belum ada lencana terbuka"
    )

    if current_streak < 7:
        next_target_days = 7
        next_target_badge = "Konsistensi 7 Hari"
    elif current_streak < 14:
        next_target_days = 14
        next_target_badge = "Vokal Virtuoso"
    else:
        next_target_days = 30
        next_target_badge = "Maestro Konservatori"

    return {
        "current_streak_days": current_streak,
        "longest_streak_days": longest_streak,
        "total_drills_completed": session_count,
        "total_sessions": session_count,
        "total_duration_seconds": total_duration_seconds,
        "total_minutes": total_minutes,
        "daily_reward_xp": daily_reward_xp,
        "total_xp": total_xp,
        "claimed_today": claimed_today,
        "unlocked_badges_count": unlocked_badges_count,
        "unlocked_badges_summary": unlocked_badges_summary,
        "next_target_days": next_target_days,
        "next_target_badge": next_target_badge,
        "dsp_algorithm": sys_cfg.dsp_algorithm if sys_cfg else "YIN_v2.4",
        "badges": badges,
    }


# FR-018 Streak Tracker & Vocal Gamification
@router.get("/analytics/streak")
def vocal_streak(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _compute_streak_stats(user, db)


@router.post("/analytics/streak/claim")
def claim_daily_streak_reward(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today_iso = datetime.now(timezone.utc).date().isoformat()
    existing = (
        db.query(AuditLog)
        .filter(
            AuditLog.actor_id == user.id,
            AuditLog.target_entity == "streak_claim",
            AuditLog.target_id == today_iso,
            AuditLog.action == "DAILY_STREAK_CLAIM",
        )
        .first()
    )
    just_claimed = False
    if not existing:
        stats_before = _compute_streak_stats(user, db)
        log = AuditLog(
            actor_id=user.id,
            target_entity="streak_claim",
            target_id=today_iso,
            action="DAILY_STREAK_CLAIM",
            reason="Klaim hadiah konsistensi latihan harian",
            details_json=json.dumps({
                "xp_awarded": stats_before["daily_reward_xp"],
                "streak_days": stats_before["current_streak_days"],
            }),
        )
        db.add(log)
        db.commit()
        just_claimed = True

    res = _compute_streak_stats(user, db)
    res["just_claimed"] = just_claimed
    return res
