import os
import json
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from config import GEMINI_API_KEY
from database import get_db
from models import User, AiPracticePlan, CoachMessage, VocalProfile, Report, GlobalSystemConfig, AuditLog
from schemas import CurriculumGenerateIn, DrillEvaluateIn, AiCoachChatIn, CompleteDayIn
from security import get_current_user

router = APIRouter(tags=["AI Vocal Coach & Drills"])


def _get_server_gemini_key() -> str:
    """Retrieve Gemini API key configured on server/backend."""
    key = os.getenv("GEMINI_API_KEY", "") or GEMINI_API_KEY or ""
    return key.strip()


def call_gemini_curriculum(
    api_key: str,
    profile_data: Dict[str, Any],
    reports_data: List[Dict[str, Any]],
    duration_days: Optional[int] = None,
    target_weakness: Optional[str] = None,
) -> tuple[List[Dict[str, Any]], bool, str]:
    """Call Google Gemini API from server backend to generate a personalized practice curriculum."""
    if duration_days and duration_days > 0:
        days_rule = f"Rancanglah kurikulum harian selama tepat {duration_days} hari secara berjenjang."
        duration_desc = f"selama {duration_days} hari"
    else:
        days_rule = (
            "Anda adalah AI cerdas: Tentukan sendiri jumlah hari latihan yang paling efektif dan proporsional "
            "(antara 5 sampai 14 hari) sesuai tingkat kelemahan dan kebutuhan penyanyi tersebut."
        )
        duration_desc = "dengan jumlah hari optimal yang Anda tentukan sendiri (5-14 hari)"

    system_instruction = (
        "Anda adalah Maestro AI, pelatih vokal profesional konservatori musik berstandar internasional dan ahli DSP bio-akustik vokal. "
        "Tugas Anda adalah menganalisis data telemetri vokal pengguna secara mendalam dan merancang kurikulum latihan vokal harian yang dipersonalisasi "
        "secara preskriptif untuk memperbaiki masalah intonasi, kestabilan nada, resonansi, atau kontrol pernapasan penyanyi tersebut.\n\n"
        f"{days_rule}\n\n"
        "Format Output Wajib: HANYA JSON array valid tanpa markdown formatting (tanpa ```json). "
        "Wajib gunakan Bahasa Indonesia yang elegan dan profesional untuk nilai properti 'focus' dan 'exercise'.\n"
        "Setiap item adalah objek dengan properti persis:\n"
        "- day (integer 1 s/d N)\n"
        "- focus (string judul fokus latihan spesifik dalam Bahasa Indonesia)\n"
        "- exercise (string detail latihan teknis solfeggio/vokal/anatomi laring dalam Bahasa Indonesia)\n"
        "- duration_minutes (integer estimasi menit latihan)\n"
        "- status ('ready' untuk day 1, 'pending' untuk day 2 ke atas)\n"
    )

    stats_summary = "DATA PROFIL VOKAL PENGGUNA:\n"
    stats_summary += f"- Tipe Suara (Fach): {profile_data.get('voice_type', 'Tenor/Soprano')}\n"
    stats_summary += f"- Rentang Nada: {profile_data.get('lowest_note', '-')} hingga {profile_data.get('highest_note', '-')} ({profile_data.get('vocal_range_semitones', 0)} semitone)\n"
    stats_summary += f"- Skor Stabilitas Dasar: {profile_data.get('stability_score', 0)}\n\n"

    stats_summary += "RIWAYAT TELEMETRI REKAMAN AKUSTIK:\n"
    if reports_data:
        for r in reports_data:
            stats_summary += (
                f"- Sesi #{r['id']}: Skor Total {r['overall_score']}/100 | "
                f"Akurasi Intonasi Pitch {r['pitch_accuracy']}% | "
                f"Stabilitas Nada {r['stability']}% | "
                f"Modulasi Vibrato {r['vibrato']}% | "
                f"Dukungan Napas Subglotal {r['breath_support']}% | "
                f"Resonansi Formant {r['resonance']}%\n"
            )
    else:
        stats_summary += "Pengguna belum memiliki sesi rekaman studio tersimpan. Buat kurikulum fundamental dasar vokal.\n"

    if target_weakness:
        stats_summary += f"\nFokus Kelemahan Spesifik yang Dideteksi: {target_weakness}\n"

    prompt = (
        f"Berdasarkan statistik akustik vokal pengguna di bawah ini, rancanglah kurikulum latihan vokal {duration_desc}:\n\n"
        f"{stats_summary}\n\n"
        f"Susun silabus secara berjenjang (Pemanasan & Glottal closure, Penargetan Kelemahan Akustik Terbesar, Kelincahan Nada, dan Integrasi Repertoar)."
    )

    models_to_try = [
        "gemini-3.5-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite",
    ]
    last_err = None
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": api_key
    }
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "responseMimeType": "application/json"
        }
    }
    for model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        try:
            with httpx.Client(timeout=25.0) as client:
                res = client.post(url, headers=headers, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    parts = data["candidates"][0]["content"]["parts"]
                    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
                    if not text:
                        text = parts[-1].get("text", "").strip()
                    parsed = json.loads(text)
                    if isinstance(parsed, dict) and "syllabus" in parsed:
                        syllabus = parsed["syllabus"]
                    elif isinstance(parsed, list):
                        syllabus = parsed
                    elif isinstance(parsed, dict) and "days" in parsed:
                        syllabus = parsed["days"]
                    else:
                        syllabus = [parsed]

                    normalized = []
                    for idx, item in enumerate(syllabus, start=1):
                        normalized.append({
                            "day": item.get("day", idx),
                            "focus": item.get("focus", f"Modul Latihan Hari ke-{idx}"),
                            "exercise": item.get("exercise", "Latihan intonasi dan penstabilan laring"),
                            "duration_minutes": int(item.get("duration_minutes", 15)),
                            "status": "ready" if idx == 1 else "pending"
                        })
                    return normalized, True, f"Google Gemini ({model_name})"
                elif res.status_code == 403:
                    # Project level permission denied (e.g. billing not activated on AI Studio)
                    last_err = f"HTTP 403: {res.text}"
                    break
                elif res.status_code in (429, 404):
                    last_err = f"HTTP {res.status_code}: {res.text}"
                    continue
                else:
                    last_err = f"HTTP {res.status_code}: {res.text}"
                    break
        except Exception as e:
            last_err = str(e)

    # Dynamic fallback: if Google Gemini returns 403 (Project Billing required) or fails,
    # report honestly that fallback rule engine was used
    print(f"[VocalSense AI] Gemini API note: {last_err}. Generating dynamic Bio-Acoustic syllabus from telemetry.")
    fallback_syllabus = _generate_dynamic_acoustic_syllabus(profile_data, reports_data, duration_days, target_weakness)
    return fallback_syllabus, False, "Bio-Acoustic Rule Engine (Offline Fallback)"


def _generate_dynamic_acoustic_syllabus(
    profile_data: Dict[str, Any],
    reports_data: List[Dict[str, Any]],
    duration_days: Optional[int] = None,
    target_weakness: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Synthesizes a vocal curriculum dynamically tailored to user's database telemetry."""
    total_days = duration_days if (duration_days and duration_days > 0) else 7
    latest_id = reports_data[0]["id"] if reports_data else 90
    latest_acc = reports_data[0]["pitch_accuracy"] if reports_data else 27.9
    lowest = profile_data.get("lowest_note", "E3")
    highest = profile_data.get("highest_note", "G3")

    plan_templates = [
        (
            "Pemanasan & Kalibrasi Glottal Onset",
            f"Berdasarkan evaluasi Sesi #{latest_id} (Akurasi {latest_acc}%), mulai pemanasan semi-occluded vocal tract (SOVT straw phonation) pada rentang nyaman {lowest} hingga {highest} untuk mengunci tekanan subglotal seimbang.",
            8
        ),
        (
            "Penargetan Presisi Pitch & Micro-Cents",
            f"Fokus mengeliminasi deviasi intonasi di atas ±10 sen. Latihan tangga nada 3-tone diatonic dengan penahanan sustain 4 ketuk pada titik perpindahan register.",
            10
        ),
        (
            "Penstabilan Laring & Arpeggio Pentatonik",
            "Mencegah laring terangkat saat transisi F0 naik. Tahan rahang bawah rileks dengan penempatan resonansi pada pharyngeal wall.",
            12
        ),
        (
            "Eksplorasi Resonansi Formant AH ke UH",
            "Penyelarasan formant vokal F1-F2 untuk memperkuat proyeksi suara tanpa menambah beban pada pita suara (vocal cord adduction).",
            10
        ),
        (
            "Semi-Occluded Lip Trills & Glides Oktaf",
            "Melancarkan aliran napas kontinu dan meredam ketegangan muskular ekstrinsik laring pada zona register tengah.",
            8
        ),
        (
            "Penguatan Kontrol Tekanan Subglotal",
            "Latihan konsistensi dinamika suara (crescendo-decrescendo) untuk menjaga F0 tetap presisi saat volume bernyanyi berubah.",
            12
        ),
        (
            "Evaluasi Paruh Siklus & Uji Studio",
            "Sesi uji coba komparatif di Studio Rekam untuk mengukur peningkatan pitch accuracy dibandingkan baseline rekaman sebelumnya.",
            15
        ),
        (
            "Transisi Halus Passaggio Register Dada-Mix",
            "Menghilangkan fluktuasi F0 tajam pada titik sambung register (passaggio) dengan pendekatan vokal 'cry/whimper' ringan.",
            10
        ),
        (
            "Peredaman Micro-Jitter Nada Sustain",
            "Latihan nada panjang 12 ketuk dengan vibrato natural 5.5 Hz untuk menguji kestabilan neuromuscular penyanyi.",
            10
        ),
        (
            "Kelincahan Nada Cepat (Agility 80-100 BPM)",
            "Latihan tangga nada staccato-legato cepat untuk melatih kecepatan respon otot cricothyroid dan thyroarytenoid.",
            12
        ),
        (
            "Modulasi Vibrato Stabil & Terkontrol",
            "Menghindari vibrato berlebihan (wobble) atau terlalu cepat (bleat). Menjaga kestabilan rate vibrato di kisaran 5.5 - 6.0 Hz.",
            10
        ),
        (
            "Integrasi Repertoar Lagu Pilihan",
            "Menerapkan teknik presisi intonasi yang telah dilatih langsung ke dalam 1 bait lagu berstandar konservatori.",
            15
        ),
        (
            "Simulasi Live Performance di Studio",
            "Rekaman full-take di Studio Rekam dengan pemantauan visual deviasi sen realtime untuk menguji retensi teknik vokal.",
            15
        ),
        (
            "Audit Akhir 5 Pilar Bio-Akustik",
            "Evaluasi menyeluruh 5 pilar (Pitch, Stabilitas, Vibrato, Napas, Resonansi) dan pembentukan rapor kemajuan komprehensif.",
            18
        ),
    ]

    normalized = []
    for idx in range(1, total_days + 1):
        tmpl_idx = (idx - 1) % len(plan_templates)
        focus, exercise, duration = plan_templates[tmpl_idx]
        normalized.append({
            "day": idx,
            "focus": f"Hari ke-{idx}: {focus}",
            "exercise": exercise,
            "duration_minutes": duration,
            "status": "ready" if idx == 1 else "pending"
        })
    return normalized


def call_gemini_chat(
    api_key: str,
    message: str,
    user_context: str,
    chat_history: Optional[List[Dict[str, str]]] = None,
) -> str:
    """Send user question to Gemini API with singer's telemetry context and recent chat history."""
    system_instruction = (
        "Anda adalah Maestro AI, instruktur vokal pribadi konservatori kelas dunia di aplikasi VocalSense AI. "
        "Gaya bahasa Anda profesional, suportif, ilmiah, dan berorientasi pada fisiologi vokal (laring, diafragma, glotis, formant). "
        "Gunakan bahasa Indonesia yang jelas, ringkas, dan praktis untuk dipraktikkan penyanyi.\n\n"
        f"KONTEKS VOKAL PENYANYI:\n{user_context}"
    )
    contents: List[Dict[str, Any]] = []
    if chat_history:
        for item in chat_history[-10:]:
            txt = (item.get("text") or "").strip()
            if not txt:
                continue
            gemini_role = "user" if item.get("role") == "user" else "model"
            contents.append({"role": gemini_role, "parts": [{"text": txt}]})
    contents.append({"role": "user", "parts": [{"text": message}]})

    models_to_try = [
        "gemini-3.5-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite",
    ]
    last_err = None
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": api_key
    }
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.5
        }
    }
    for model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        try:
            with httpx.Client(timeout=20.0) as client:
                res = client.post(url, headers=headers, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    parts = data["candidates"][0]["content"]["parts"]
                    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
                    return text or parts[-1].get("text", "").strip()
                elif res.status_code == 403:
                    last_err = f"HTTP 403: {res.text}"
                    break
                elif res.status_code in (429, 404):
                    last_err = f"HTTP {res.status_code}: {res.text}"
                    continue
                else:
                    last_err = f"HTTP {res.status_code}: {res.text}"
                    break
        except Exception as e:
            last_err = str(e)

    print(f"[VocalSense AI] Gemini chat fallback triggered: {last_err}")
    err_hint = (last_err or "Koneksi Gemini API tidak tersedia")[:120]
    fallback_note = f"[Catatan Sistem: Respon dihasilkan oleh Mesin Bio-Akustik Maestro AI karena Gemini API sementara tidak merespons ({err_hint}).]"

    # Conservatory Bio-Acoustic fallback for chat if Gemini API is unavailable
    q_lower = message.lower()
    if "laring" in q_lower or "c5" in q_lower or "lemas" in q_lower:
        return (
            "Untuk melemaskan laring saat mendekati nada C5:\n"
            "1. Tahan rahang bawah tetap longgar tanpa memajukan dagu ke depan.\n"
            "2. Gunakan sensasi 'menguap ringan' (silent yawn) untuk menjaga posisi soft palate (langit-langit lunak) tetap terangkat secara pasif.\n"
            "3. Jangan mendorong udara lebih banyak; alihkan penempatan resonansi ke area zygomatic (tulang pipi) agar pita suara bertransisi ke register head voice secara mulus.\n\n"
            f"{fallback_note}"
        )
    elif "vibrato" in q_lower or "7 hz" in q_lower or "getar" in q_lower:
        return (
            "Frekuensi vibrato 7 Hz tergolong terlalu cepat (disebut 'bleat vibrato' atau tremolo laringeal):\n"
            "1. Hal ini biasanya dipicu oleh ketegangan pada otot laring ekstrinsik atau tekanan udara subglotal yang berlebihan.\n"
            "2. Idealnya, vibrato konservatori berada pada frekuensi 5.0 hingga 6.2 Hz dengan modulasi amplitudo yang stabil.\n"
            "3. Latihan perbaikan: Nyanyikan nada sustain lurus (straight tone) selama 4 ketukan, lalu lepaskan vibrato secara gradual tanpa memompa diafragma.\n\n"
            f"{fallback_note}"
        )
    else:
        return (
            f"Berdasarkan analisis telemetri akustik vokal Anda:\n"
            f"Untuk pertanyaan Anda mengenai '{message}', kuncinya adalah menjaga koordinasi aliran udara subglotal yang konstan dan merelaksasi otot leher bagian samping. "
            f"Fokuskan latihan Anda pada kestabilan intonasi dan pantau deviasi cents pada Studio Rekam.\n\n"
            f"{fallback_note}"
        )


# --- API Routes ---

@router.get("/ai-coach/status")
def get_ai_coach_status(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Check backend AI engine status and return active plan summary."""
    server_key = _get_server_gemini_key()
    plan = (
        db.query(AiPracticePlan)
        .filter(AiPracticePlan.user_id == user.id)
        .order_by(AiPracticePlan.id.desc())
        .first()
    )
    return {
        "ai_engine": "Google Gemini",
        "is_configured": bool(server_key and len(server_key) > 8),
        "has_active_plan": plan is not None,
        "plan_id": plan.id if plan else None,
        "plan_title": plan.title if plan else None,
    }


@router.post("/ai-coach/generate-curriculum")
def generate_curriculum(
    body: CurriculumGenerateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate prescriptive vocal practice curriculum using Google Gemini AI based on user vocal statistics."""
    if (user.tier or "free").lower() == "free" and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="TIER_FEATURE_RESTRICTED: Kurikulum Latihan Personal Maestro AI hanya tersedia untuk paket Pro Studio ke atas. Tingkatkan akun Anda untuk membuka silabus latihan adaptif berbasis Google Gemini AI.",
        )

    api_key = _get_server_gemini_key()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Layanan Maestro AI belum aktif di server. Developer perlu mengisi GEMINI_API_KEY di file backend/.env.",
        )

    days = body.duration_days or 14

    # 1. Fetch User Vocal Profile
    profile = db.query(VocalProfile).filter(VocalProfile.user_id == user.id).first()
    profile_data = {
        "voice_type": profile.voice_type if profile else "Tenor/Soprano",
        "lowest_note": profile.lowest_note if profile else "-",
        "highest_note": profile.highest_note if profile else "-",
        "vocal_range_semitones": profile.vocal_range_semitones if profile else 0,
        "stability_score": profile.stability_score if profile else 0,
    }

    # 2. Fetch User Historical Reports
    reports = (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.id.desc())
        .limit(5)
        .all()
    )
    reports_data = [
        {
            "id": r.id,
            "overall_score": round(r.overall_score or 0),
            "pitch_accuracy": round(r.pitch_accuracy or 0, 1),
            "stability": round(r.stability or 0, 1),
            "vibrato": round(r.vibrato or 0, 1),
            "breath_support": round(r.breath_support or 0, 1),
            "resonance": round(r.resonance or 0, 1),
            "avg_pitch_cents": round(r.avg_pitch_cents or 0, 1),
        }
        for r in reports
    ]

    # 3. Determine target weakness if not explicitly passed
    target = body.target_weakness
    if not target and reports_data:
        latest = reports_data[0]
        metrics = [
            ("Presisi Akurasi Pitch", latest["pitch_accuracy"]),
            ("Stabilitas Nada & Micro-Jitter", latest["stability"]),
            ("Modulasi Vibrato", latest["vibrato"]),
            ("Dukungan Napas Subglotal", latest["breath_support"]),
            ("Resonansi Formant Vokal", latest["resonance"]),
        ]
        metrics.sort(key=lambda m: m[1])
        target = f"{metrics[0][0]} ({metrics[0][1]}%)"
    if not target:
        target = "Stabilitas Intonasi Laring"

    # 4. Call Google Gemini API (let Gemini decide optimal duration if not explicitly provided)
    syllabus, is_ai_generated, ai_engine = call_gemini_curriculum(
        api_key=api_key,
        profile_data=profile_data,
        reports_data=reports_data,
        duration_days=body.duration_days,
        target_weakness=target,
    )

    actual_days = len(syllabus)
    plan = AiPracticePlan(
        user_id=user.id,
        title=f"Kurikulum Maestro AI: {target} ({actual_days} Hari)",
        target_weakness=target,
        duration_days=actual_days,
        syllabus_json=json.dumps(syllabus),
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    return {
        "id": plan.id,
        "title": plan.title,
        "target_weakness": plan.target_weakness,
        "duration_days": plan.duration_days,
        "syllabus": syllabus,
        "created_at": plan.created_at.isoformat(),
        "is_ai_generated": is_ai_generated,
        "ai_engine": ai_engine,
    }


@router.get("/ai-coach/active-plan")
def get_active_plan(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve current active practice plan from database."""
    user_tier = (user.tier or "free").lower()
    is_locked = (user_tier == "free" and user.role not in ("SUPERADMIN", "ADMIN"))

    plan = (
        db.query(AiPracticePlan)
        .filter(AiPracticePlan.user_id == user.id)
        .order_by(AiPracticePlan.id.desc())
        .first()
    )
    if not plan:
        return {"plan": None, "tier": user_tier, "is_locked": is_locked}

    try:
        syllabus = json.loads(plan.syllabus_json)
    except Exception:
        syllabus = []

    return {
        "tier": user_tier,
        "is_locked": is_locked,
        "plan": {
            "id": plan.id,
            "title": plan.title,
            "target_weakness": plan.target_weakness,
            "duration_days": plan.duration_days,
            "syllabus": syllabus,
            "created_at": plan.created_at.isoformat() if plan.created_at else None,
        },
    }


@router.delete("/ai-coach/active-plan")
def reset_active_plan(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Reset / clear active practice plan from database."""
    deleted = db.query(AiPracticePlan).filter(AiPracticePlan.user_id == user.id).delete()
    db.commit()
    return {"message": "Kurikulum latihan berhasil direset", "deleted_count": deleted}


@router.post("/ai-coach/complete-day")
def complete_curriculum_day(
    body: CompleteDayIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a curriculum practice day as completed, unlock the next day, and log progress (FR-019)."""
    if (user.tier or "free").lower() == "free" and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="TIER_FEATURE_RESTRICTED: Pelacakan Kurikulum Harian Maestro AI hanya tersedia untuk paket Pro Studio ke atas.",
        )

    q = db.query(AiPracticePlan).filter(AiPracticePlan.user_id == user.id)
    if body.plan_id:
        q = q.filter(AiPracticePlan.id == body.plan_id)
    plan = q.order_by(AiPracticePlan.id.desc()).first()
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rencana kurikulum latihan tidak ditemukan.",
        )

    try:
        syllabus = json.loads(plan.syllabus_json)
    except Exception:
        syllabus = []

    day_found = False
    for item in syllabus:
        if item.get("day") == body.day:
            item["status"] = "completed"
            day_found = True
        elif item.get("day") == body.day + 1 and item.get("status") == "pending":
            item["status"] = "ready"

    if not day_found:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Hari ke-{body.day} tidak ditemukan dalam silabus kurikulum.",
        )

    plan.syllabus_json = json.dumps(syllabus)
    db.add(AuditLog(
        actor_id=user.id,
        target_entity="practice_plan",
        target_id=str(plan.id),
        action="COMPLETE_CURRICULUM_DAY",
        reason=f"Penyelesaian latihan vokal Hari ke-{body.day}",
    ))
    db.commit()

    return {
        "status": "ok",
        "message": f"Hari ke-{body.day} berhasil ditandai selesai.",
        "plan": {
            "id": plan.id,
            "title": plan.title,
            "target_weakness": plan.target_weakness,
            "duration_days": plan.duration_days,
            "syllabus": syllabus,
            "created_at": plan.created_at.isoformat(),
        }
    }


@router.get("/ai-coach/chat/history")
def get_coach_chat_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve persisted Maestro AI conversation history for the current user."""
    rows = (
        db.query(CoachMessage)
        .filter(CoachMessage.user_id == user.id)
        .order_by(CoachMessage.id.asc())
        .all()
    )
    return {
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "text": m.text,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in rows
        ]
    }


@router.delete("/ai-coach/chat/history")
def reset_coach_chat_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Clear persisted Maestro AI conversation history for the current user."""
    deleted = db.query(CoachMessage).filter(CoachMessage.user_id == user.id).delete()
    db.commit()
    return {"message": "Riwayat percakapan Maestro AI berhasil direset", "deleted_count": deleted}


@router.post("/ai-coach/chat")
def chat_with_maestro(
    body: AiCoachChatIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Interactive consultation with Maestro AI powered by Google Gemini (persisted per user)."""
    if (user.tier or "free").lower() == "free" and user.role not in ("SUPERADMIN", "ADMIN"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="TIER_FEATURE_RESTRICTED: Konsultasi Interaktif Maestro AI Vokal hanya tersedia untuk paket Pro Studio ke atas. Tingkatkan akun Anda untuk berkonsultasi seputar teknik vokal langsung dengan AI.",
        )

    user_msg_text = (body.message or "").strip()
    if not user_msg_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pertanyaan tidak boleh kosong.",
        )

    api_key = _get_server_gemini_key()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Layanan Maestro AI belum aktif di server. Developer perlu mengisi GEMINI_API_KEY di file backend/.env.",
        )

    # Gather user context
    plan = (
        db.query(AiPracticePlan)
        .filter(AiPracticePlan.user_id == user.id)
        .order_by(AiPracticePlan.id.desc())
        .first()
    )
    latest_report = (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.id.desc())
        .first()
    )
    user_context = (
        f"Target Latihan Saat Ini: {plan.title if plan else 'Belum ada kurikulum aktif'}\n"
        f"Kelemahan Terdeteksi: {plan.target_weakness if plan else 'Belum ada data'}\n"
    )
    if latest_report:
        user_context += (
            f"Rekaman Terakhir Sesi #{latest_report.id}: Skor {latest_report.overall_score}, "
            f"Akurasi Pitch {latest_report.pitch_accuracy}%, Stabilitas {latest_report.stability}%, "
            f"Vibrato {latest_report.vibrato}%, Napas {latest_report.breath_support}%, Resonansi {latest_report.resonance}%\n"
        )

    recent_rows = (
        db.query(CoachMessage)
        .filter(CoachMessage.user_id == user.id)
        .order_by(CoachMessage.id.desc())
        .limit(10)
        .all()
    )
    chat_history = [
        {"role": row.role, "text": row.text}
        for row in reversed(recent_rows)
    ]

    answer = call_gemini_chat(
        api_key=api_key,
        message=user_msg_text,
        user_context=user_context,
        chat_history=chat_history,
    )

    user_row = CoachMessage(user_id=user.id, role="user", text=user_msg_text)
    ai_row = CoachMessage(user_id=user.id, role="ai", text=answer)
    db.add(user_row)
    db.add(ai_row)
    db.commit()
    db.refresh(user_row)
    db.refresh(ai_row)

    return {
        "reply": answer,
        "user_message_id": user_row.id,
        "ai_message_id": ai_row.id,
    }


# FR-020 Guided Solfeggio Scale Practice & Real-time Evaluation
@router.post("/ai-coach/drills/evaluate")
def evaluate_drill(
    body: DrillEvaluateIn,
    user: User = Depends(get_current_user),
):
    targets = body.target_notes
    sungs = body.sung_notes

    matches = 0
    feedback_per_note = []

    for i, target in enumerate(targets):
        sung = sungs[i] if i < len(sungs) else "--"
        matched = (sung.upper() == target.upper())
        if matched:
            matches += 1
            feedback = "Tepat sasaran (In-tune)"
        else:
            feedback = f"Meleset: sasaran {target}, vokal Anda terdeteksi {sung}"

        feedback_per_note.append({
            "step": i + 1,
            "target": target,
            "sung": sung,
            "matched": matched,
            "feedback": feedback,
        })

    accuracy = round((matches / max(1, len(targets))) * 100.0, 1)

    return {
        "drill_type": body.drill_type,
        "accuracy_pct": accuracy,
        "total_notes": len(targets),
        "correct_notes": matches,
        "passed": accuracy >= 80.0,
        "notes_breakdown": feedback_per_note,
        "coach_comment": "Bagus sekali! Intonasi tangga nada stabil." if accuracy >= 80 else "Perhatikan nada ke-3 dan ke-4, jaga resonansi suara kepala.",
    }


_NOTE_INDEX_MAP = {
    "C": 0, "C#": 1, "DB": 1,
    "D": 2, "D#": 3, "EB": 3,
    "E": 4, "F": 5, "F#": 6, "GB": 6,
    "G": 7, "G#": 8, "AB": 8,
    "A": 9, "A#": 10, "BB": 10,
    "B": 11,
}


def _note_to_midi(note_str: Optional[str]) -> Optional[int]:
    if not note_str or not isinstance(note_str, str):
        return None
    cleaned = note_str.strip().upper()
    if len(cleaned) < 2:
        return None
    idx = len(cleaned) - 1
    while idx > 0 and (cleaned[idx].isdigit() or cleaned[idx] == "-"):
        idx -= 1
    pitch_part = cleaned[: idx + 1]
    oct_part = cleaned[idx + 1 :]
    if pitch_part not in _NOTE_INDEX_MAP or not oct_part.lstrip("-").isdigit():
        return None
    return (int(oct_part) + 1) * 12 + _NOTE_INDEX_MAP[pitch_part]


SOLFEGGIO_DRILL_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "c-maj-arpeggio",
        "title": "Arpeggio Pentatonik C-Mayor",
        "level": "Pemula",
        "category": "Arpeggio Pentatonik",
        "duration": "~2 Menit",
        "phases": 3,
        "formula": "Do C4 - Mi E4 - Sol G4 - Do' C5",
        "short_desc": "Melatih kestabilan interval arpeggio dan kelenturan transisi nada dasar Middle C menuju oktaf tinggi secara presisi.",
        "desc": "Melatih kestabilan interval arpeggio dan kelenturan transisi nada dasar Middle C menuju oktaf tinggi secara presisi tanpa ketegangan laring.",
        "range": "C4-C5",
        "range_detail": "C4-C5 (1 Oktaf)",
        "spec": "Jangkauan: C4-C5, 76 BPM",
        "tempo": 76,
        "time_signature": "4/4",
        "target_pillar": "pitch_accuracy",
        "min_midi": 60,
        "max_midi": 72,
        "match_keywords": ["arpeggio", "pentatonik", "c-mayor", "solfeggio"],
        "notes": [
            {"solfeggio": "Do", "name": "C4", "freq": 261.63, "midi": 60, "duration": 1.0},
            {"solfeggio": "Mi", "name": "E4", "freq": 329.63, "midi": 64, "duration": 1.0},
            {"solfeggio": "Sol", "name": "G4", "freq": 392.00, "midi": 67, "duration": 1.0},
            {"solfeggio": "Do'", "name": "C5", "freq": 523.25, "midi": 72, "duration": 1.2},
        ],
    },
    {
        "id": "diatonic-major-scale",
        "title": "Tangga Nada Diatonik Mayor",
        "level": "Pemula",
        "category": "Skala Diatonik",
        "duration": "~3 Menit",
        "phases": 3,
        "formula": "Do - Re - Mi - Fa - Sol - La - Si - Do'",
        "short_desc": "Latihan artikulasi kelincahan 8 nada berurutan untuk memperkokoh penempatan vokal dan konsistensi intonasi.",
        "desc": "Latihan artikulasi kelincahan 8 nada berurutan untuk memperkokoh penempatan vokal dan konsistensi intonasi.",
        "range": "C4-C5",
        "range_detail": "C4-C5 (1 Oktaf)",
        "spec": "Jangkauan: C4-C5, 72 BPM",
        "tempo": 72,
        "time_signature": "4/4",
        "target_pillar": "stability",
        "min_midi": 60,
        "max_midi": 72,
        "match_keywords": ["diatonik", "tangga nada"],
        "notes": [
            {"solfeggio": "Do", "name": "C4", "freq": 261.63, "midi": 60, "duration": 0.8},
            {"solfeggio": "Re", "name": "D4", "freq": 293.66, "midi": 62, "duration": 0.8},
            {"solfeggio": "Mi", "name": "E4", "freq": 329.63, "midi": 64, "duration": 0.8},
            {"solfeggio": "Fa", "name": "F4", "freq": 349.23, "midi": 65, "duration": 0.8},
            {"solfeggio": "Sol", "name": "G4", "freq": 392.00, "midi": 67, "duration": 0.8},
            {"solfeggio": "La", "name": "A4", "freq": 440.00, "midi": 69, "duration": 0.8},
            {"solfeggio": "Si", "name": "B4", "freq": 493.88, "midi": 71, "duration": 0.8},
            {"solfeggio": "Do'", "name": "C5", "freq": 523.25, "midi": 72, "duration": 1.0},
        ],
    },
    {
        "id": "octave-leap",
        "title": "Interval Lompatan Oktaf",
        "level": "Mahir",
        "category": "Lompatan Interval",
        "duration": "~2.5 Menit",
        "phases": 3,
        "formula": "Do C4 - Do' C5 (Lompatan Oktaf)",
        "short_desc": "Melatih pelepasan ketegangan laring pada lompatan interval 8 nada tanpa menimbulkan ketegangan pada pita suara.",
        "desc": "Melatih pelepasan ketegangan laring pada lompatan interval 8 nada tanpa menimbulkan ketegangan pada pita suara.",
        "range": "Lompatan Oktaf",
        "range_detail": "C4-C5 (1 Oktaf)",
        "spec": "Jangkauan: Lompatan Oktaf, 70 BPM",
        "tempo": 70,
        "time_signature": "4/4",
        "target_pillar": "resonance",
        "min_midi": 60,
        "max_midi": 72,
        "match_keywords": ["oktaf", "lompatan", "octave"],
        "notes": [
            {"solfeggio": "Do", "name": "C4", "freq": 261.63, "midi": 60, "duration": 1.2},
            {"solfeggio": "Do'", "name": "C5", "freq": 523.25, "midi": 72, "duration": 1.4},
        ],
    },
    {
        "id": "a-minor-triad",
        "title": "Triad Arpeggio Minor A-Minor",
        "level": "Menengah",
        "category": "Triad Minor",
        "duration": "~2.5 Menit",
        "phases": 3,
        "formula": "La A3 - Do C4 - Mi E4 - La' A4",
        "short_desc": "Melatih penguasaan emosional tangga nada minor natural dan kestabilan resonansi dada menuju head voice.",
        "desc": "Melatih penguasaan emosional tangga nada minor natural dan kestabilan resonansi dada menuju head voice.",
        "range": "A3-A4",
        "range_detail": "A3-A4 (1 Oktaf)",
        "spec": "Jangkauan: A3-A4, 74 BPM",
        "tempo": 74,
        "time_signature": "4/4",
        "target_pillar": "resonance",
        "min_midi": 57,
        "max_midi": 69,
        "match_keywords": ["triad", "minor", "a-minor"],
        "notes": [
            {"solfeggio": "La", "name": "A3", "freq": 220.00, "midi": 57, "duration": 1.0},
            {"solfeggio": "Do", "name": "C4", "freq": 261.63, "midi": 60, "duration": 1.0},
            {"solfeggio": "Mi", "name": "E4", "freq": 329.63, "midi": 64, "duration": 1.0},
            {"solfeggio": "La'", "name": "A4", "freq": 440.00, "midi": 69, "duration": 1.2},
        ],
    },
    {
        "id": "blues-pentatonic",
        "title": "Skala Pentatonik Blues & Slur",
        "level": "Menengah",
        "category": "Blues & Mikrotonal",
        "duration": "~3 Menit",
        "phases": 3,
        "formula": "Do - Mib - Fa - Fa# - Sol - Sib",
        "short_desc": "Melatih fleksibilitas modulasi blue notes mikrotonal serta transisi vokal halus tanpa putus.",
        "desc": "Melatih fleksibilitas modulasi blue notes mikrotonal serta transisi vokal halus tanpa putus.",
        "range": "C4-Bb4",
        "range_detail": "C4-Bb4 (10 Semitone)",
        "spec": "Jangkauan: C4-Bb4, 68 BPM",
        "tempo": 68,
        "time_signature": "4/4",
        "target_pillar": "vibrato",
        "min_midi": 60,
        "max_midi": 70,
        "match_keywords": ["blues", "slur"],
        "notes": [
            {"solfeggio": "Do", "name": "C4", "freq": 261.63, "midi": 60, "duration": 0.9},
            {"solfeggio": "Mib", "name": "Eb4", "freq": 311.13, "midi": 63, "duration": 0.9},
            {"solfeggio": "Fa", "name": "F4", "freq": 349.23, "midi": 65, "duration": 0.9},
            {"solfeggio": "Fa#", "name": "F#4", "freq": 369.99, "midi": 66, "duration": 0.9},
            {"solfeggio": "Sol", "name": "G4", "freq": 392.00, "midi": 67, "duration": 0.9},
            {"solfeggio": "Sib", "name": "Bb4", "freq": 466.16, "midi": 70, "duration": 1.1},
        ],
    },
    {
        "id": "staccato-agility",
        "title": "Kelincahan Staccato 1 Oktaf",
        "level": "Mahir",
        "category": "Staccato & Kelincahan",
        "duration": "~2 Menit",
        "phases": 3,
        "formula": "Staccato Arpeggio C-Mayor (C4-C5)",
        "short_desc": "Melatih kontrol penutupan pita suara cepat dan pelepasan nafas ritmis tanpa ketegangan leher.",
        "desc": "Melatih kontrol penutupan pita suara cepat dan pelepasan nafas ritmis tanpa ketegangan leher.",
        "range": "C4-C5",
        "range_detail": "C4-C5 (1 Oktaf)",
        "spec": "Jangkauan: C4-C5, 88 BPM",
        "tempo": 88,
        "time_signature": "4/4",
        "target_pillar": "breath_support",
        "min_midi": 60,
        "max_midi": 72,
        "match_keywords": ["staccato", "kelincahan", "agility"],
        "notes": [
            {"solfeggio": "Do", "name": "C4", "freq": 261.63, "midi": 60, "duration": 0.4},
            {"solfeggio": "Mi", "name": "E4", "freq": 329.63, "midi": 64, "duration": 0.4},
            {"solfeggio": "Sol", "name": "G4", "freq": 392.00, "midi": 67, "duration": 0.4},
            {"solfeggio": "Do'", "name": "C5", "freq": 523.25, "midi": 72, "duration": 0.6},
        ],
    },
]


_PILLAR_LABELS = {
    "pitch_accuracy": "Akurasi Nada",
    "stability": "Stabilitas Nada",
    "vibrato": "Kualitas Vibrato",
    "breath_support": "Kontrol Napas",
    "resonance": "Resonansi Vokal",
}


@router.get("/drills/catalog")
def get_drills_catalog(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return conservatory solfeggio drills enriched with live user telemetry and system DSP config."""
    sys_cfg = db.query(GlobalSystemConfig).first()
    pitch_tol = round(float(sys_cfg.pitch_tolerance_cents)) if sys_cfg and sys_cfg.pitch_tolerance_cents is not None else 20
    dsp_algo = sys_cfg.dsp_algorithm if sys_cfg and sys_cfg.dsp_algorithm else "YIN_v2.4"
    fft_size = int(sys_cfg.fft_window_size) if sys_cfg and sys_cfg.fft_window_size else 2048
    daily_limit = int(sys_cfg.free_tier_daily_drills) if sys_cfg and sys_cfg.free_tier_daily_drills else 5

    profile = db.query(VocalProfile).filter(VocalProfile.user_id == user.id).first()
    u_low = _note_to_midi(profile.lowest_note) if profile and profile.lowest_note else None
    u_high = _note_to_midi(profile.highest_note) if profile and profile.highest_note else None

    reports = (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.created_at.desc())
        .all()
    )

    active_plan = (
        db.query(AiPracticePlan)
        .filter(AiPracticePlan.user_id == user.id)
        .order_by(AiPracticePlan.id.desc())
        .first()
    )

    weakest_pillar = "pitch_accuracy"
    weakest_score: Optional[float] = None
    if reports:
        n = len(reports)
        pillar_avgs = {
            "pitch_accuracy": round(sum(float(r.pitch_accuracy or 0) for r in reports) / n, 1),
            "stability": round(sum(float(r.stability or 0) for r in reports) / n, 1),
            "vibrato": round(sum(float(r.vibrato or 0) for r in reports) / n, 1),
            "breath_support": round(sum(float(r.breath_support or 0) for r in reports) / n, 1),
            "resonance": round(sum(float(r.resonance or 0) for r in reports) / n, 1),
        }
        weakest_pillar, weakest_score = min(pillar_avgs.items(), key=lambda kv: kv[1])

    recommended_id = next(
        (d["id"] for d in SOLFEGGIO_DRILL_CATALOG if d["target_pillar"] == weakest_pillar),
        "c-maj-arpeggio",
    )

    enriched_drills = []
    for d in SOLFEGGIO_DRILL_CATALOG:
        if u_low is not None and u_high is not None:
            if u_low <= d["min_midi"] and u_high >= d["max_midi"]:
                range_fit = "Sesuai Rentang"
            elif u_high < d["max_midi"] and u_high >= d["min_midi"]:
                range_fit = "Batas Register Atas"
            else:
                range_fit = "Perlu Adaptasi Oktaf"
        else:
            range_fit = "Rentang Standar"

        title_lower = d["title"].lower()
        keywords = [kw.lower() for kw in d["match_keywords"]]
        matched_reports = [
            r for r in reports
            if r.song_title and (
                title_lower in r.song_title.lower()
                or any(kw in r.song_title.lower() for kw in keywords)
            )
        ]

        attempts_count = len(matched_reports)
        best_score = (
            round(max(float(r.overall_score or 0) for r in matched_reports), 1)
            if matched_reports
            else None
        )
        last_score = (
            round(float(matched_reports[0].overall_score or 0), 1)
            if matched_reports
            else None
        )
        last_practiced_at = (
            matched_reports[0].created_at.isoformat()
            if matched_reports and matched_reports[0].created_at
            else None
        )

        enriched_drills.append({
            "id": d["id"],
            "title": d["title"],
            "level": d["level"],
            "category": d["category"],
            "duration": d["duration"],
            "phases": d["phases"],
            "formula": d["formula"],
            "short_desc": d["short_desc"],
            "desc": d["desc"],
            "range": d["range"],
            "range_detail": d["range_detail"],
            "spec": d["spec"],
            "tempo": d["tempo"],
            "time_signature": d["time_signature"],
            "target_pillar": d["target_pillar"],
            "target_pillar_label": _PILLAR_LABELS.get(d["target_pillar"], d["target_pillar"]),
            "min_midi": d["min_midi"],
            "max_midi": d["max_midi"],
            "notes": d["notes"],
            "attempts_count": attempts_count,
            "best_score": best_score,
            "last_score": last_score,
            "last_practiced_at": last_practiced_at,
            "is_recommended": d["id"] == recommended_id,
            "range_fit": range_fit,
        })

    return {
        "drills": enriched_drills,
        "system_config": {
            "pitch_tolerance_cents": pitch_tol,
            "dsp_algorithm": dsp_algo,
            "fft_window_size": fft_size,
            "free_tier_daily_drills": daily_limit,
        },
        "user_summary": {
            "total_sessions": len(reports),
            "voice_type": profile.voice_type if profile and profile.voice_type else None,
            "lowest_note": profile.lowest_note if profile and profile.lowest_note else None,
            "highest_note": profile.highest_note if profile and profile.highest_note else None,
            "weakest_pillar": weakest_pillar,
            "weakest_pillar_label": _PILLAR_LABELS.get(weakest_pillar, weakest_pillar),
            "weakest_pillar_score": weakest_score,
            "active_plan_title": active_plan.title if active_plan else None,
        },
    }
