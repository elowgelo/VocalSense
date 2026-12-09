import io
import os
import subprocess
import uuid

import numpy as np
from scipy.io import wavfile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import pytest
from fastapi.testclient import TestClient  # noqa: E402
from database import Base, get_db  # noqa: E402
from dsp import analyze_audio_signal, decode_audio_bytes, _find_ffmpeg  # noqa: E402
from main import app  # noqa: E402

TEST_DSP_DB_URL = "sqlite:///./test_dsp_isolated.db"
dsp_test_engine = create_engine(TEST_DSP_DB_URL, connect_args={"check_same_thread": False})
DspTestingSession = sessionmaker(autocommit=False, autoflush=False, bind=dsp_test_engine)


def override_dsp_get_db():
    db = DspTestingSession()
    try:
        yield db
    finally:
        db.close()


client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_dsp_db():
    Base.metadata.create_all(bind=dsp_test_engine)
    app.dependency_overrides[get_db] = override_dsp_get_db
    yield
    app.dependency_overrides.pop(get_db, None)
    Base.metadata.drop_all(bind=dsp_test_engine)
    if os.path.exists("./test_dsp_isolated.db"):
        try:
            os.remove("./test_dsp_isolated.db")
        except Exception:
            pass


def _make_wav_bytes(samples: np.ndarray, sr: int = 22050) -> bytes:
    buf = io.BytesIO()
    pcm = np.clip(samples * 32767.0, -32767, 32767).astype(np.int16)
    wavfile.write(buf, sr, pcm)
    return buf.getvalue()


def _register_and_login(tier: str = "free"):
    email = f"dsp_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/register",
        json={"name": "DSP Tester", "email": email, "password": "password123", "tier": tier},
    )
    res = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_pure_440hz_a4_wav():
    sr = 22050
    t = np.linspace(0, 2.5, int(sr * 2.5), endpoint=False)
    wave = 0.5 * np.sin(2.0 * np.pi * 440.0 * t)
    wav_bytes = _make_wav_bytes(wave, sr)

    samples, orig_sr, dur = decode_audio_bytes(wav_bytes, "a4.wav", target_sr=22050)
    assert abs(dur - 2.5) < 0.05
    res = analyze_audio_signal(samples, analysis_sr=22050, orig_sr=orig_sr)

    assert res["voiced_detected"] is True
    assert 438.0 <= res["acoustic_meta"]["median_f0_hz"] <= 442.0
    assert res["metrics"]["pitch_accuracy"] >= 95.0
    assert res["avg_pitch_cents"] < 5.0
    assert res["metrics"]["vibrato_rate_hz"] == 0.0
    assert res["metrics"]["stability"] >= 90.0
    assert res["metrics"]["breath_support"] >= 90.0


def test_detuned_flat_432hz_wav():
    sr = 22050
    t = np.linspace(0, 2.0, int(sr * 2.0), endpoint=False)
    wave = 0.5 * np.sin(2.0 * np.pi * 432.0 * t)
    res = analyze_audio_signal(wave.astype(np.float32), analysis_sr=sr, orig_sr=sr)

    assert res["voiced_detected"] is True
    assert res["metrics"]["pitch_accuracy"] <= 10.0
    assert res["metrics"]["flat_notes_count"] >= 1
    assert len(res["anomalies"]) >= 1
    assert res["anomalies"][0]["type"] == "flat"


def test_vibrato_6hz_fm_wave():
    sr = 22050
    t = np.linspace(0, 2.5, int(sr * 2.5), endpoint=False)
    # 440 Hz carrier with 6.0 Hz LFO (+/- 60 cents ~= +/- 15.5 Hz)
    f_lfo = 6.0
    delta_f = 15.5
    phase = 2.0 * np.pi * (440.0 * t - (delta_f / f_lfo) * np.cos(2.0 * np.pi * f_lfo * t) / (2.0 * np.pi))
    wave = 0.5 * np.sin(phase)
    res = analyze_audio_signal(wave.astype(np.float32), analysis_sr=sr, orig_sr=sr)

    assert res["voiced_detected"] is True
    assert 5.2 <= res["metrics"]["vibrato_rate_hz"] <= 6.8
    assert res["metrics"]["vibrato_extent_cents"] >= 30.0
    assert res["metrics"]["vibrato"] >= 80.0


def test_3_band_fft_resonance():
    sr = 22050
    t = np.linspace(0, 1.5, int(sr * 1.5), endpoint=False)

    # Chest band (100-400 Hz) -> 220 Hz
    r_chest = analyze_audio_signal((0.5 * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32), sr, sr)
    assert r_chest["metrics"]["resonance_chest_pct"] > 80.0

    # Mask band (400-2000 Hz) -> 1000 Hz
    r_mask = analyze_audio_signal((0.5 * np.sin(2 * np.pi * 1000.0 * t)).astype(np.float32), sr, sr)
    assert r_mask["metrics"]["resonance_mask_pct"] > 80.0

    # Head band (2000-5000 Hz) -> 3000 Hz (note: YIN still tracks up to 1150 Hz, so add 300 Hz fundamental + strong 3000 Hz harmonic)
    sig_head = (0.15 * np.sin(2 * np.pi * 300.0 * t) + 0.65 * np.sin(2 * np.pi * 3000.0 * t)).astype(np.float32)
    r_head = analyze_audio_signal(sig_head, sr, sr)
    assert r_head["metrics"]["resonance_head_pct"] > 80.0


def test_100_percent_silence_returns_zero():
    sr = 22050
    silence = np.zeros(int(sr * 2.0), dtype=np.float32)
    res = analyze_audio_signal(silence, sr, sr)

    assert res["voiced_detected"] is False
    assert res["metrics"]["overall_score"] == 0.0
    assert res["metrics"]["pitch_accuracy"] == 0.0
    assert res["metrics"]["resonance"] == 0.0
    assert res["metrics"]["breath_support"] == 0.0
    assert res["piano_roll"] == []


def test_e2e_webm_analyze_and_security():
    ffmpeg_bin = _find_ffmpeg()
    assert ffmpeg_bin is not None, "ffmpeg must be available for WebM decoding tests"

    sr = 22050
    t1 = np.linspace(0, 1.2, int(sr * 1.2), endpoint=False)
    t2 = np.linspace(0, 1.2, int(sr * 1.2), endpoint=False)
    wave = np.concatenate([0.5 * np.sin(2 * np.pi * 440.0 * t1), 0.5 * np.sin(2 * np.pi * 523.25 * t2)])
    wav_bytes = _make_wav_bytes(wave, sr)

    proc = subprocess.run(
        [ffmpeg_bin, "-nostdin", "-hide_banner", "-loglevel", "error", "-i", "pipe:0", "-c:a", "libopus", "-f", "webm", "pipe:1"],
        input=wav_bytes,
        capture_output=True,
        timeout=20,
    )
    assert proc.returncode == 0 and len(proc.stdout) > 100
    webm_bytes = proc.stdout

    headers_a = _register_and_login(tier="premium")
    headers_b = _register_and_login(tier="premium")

    resp = client.post(
        "/api/v1/voice/analyze-singing",
        headers=headers_a,
        files={"file": ("take.webm", webm_bytes, "audio/webm")},
        data={"song_title": "A4 to C5 WebM Test"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["voiced_detected"] is True
    assert data["metrics"]["pitch_accuracy"] >= 85.0
    assert len(data["piano_roll"]) >= 2
    assert data["audio_url"].endswith(".webm")

    # Silent report creation keeps 0.0 (no 85.0 inflation)
    rep_res = client.post(
        "/api/v1/reports",
        headers=headers_a,
        json={
            "song_title": "Silent Take",
            "overall_score": 0.0,
            "pitch_accuracy": 0.0,
            "stability": 0.0,
            "vibrato": 0.0,
            "resonance": 0.0,
            "breath_support": 0.0,
            "duration_seconds": 2.0,
            "notes_detected": "",
        },
    )
    assert rep_res.status_code == 201
    rep_json = rep_res.json()
    assert rep_json["overall_score"] == 0.0
    assert rep_json["pitch_accuracy"] == 0.0
    rep_id = rep_json["id"]

    # User B cannot export User A's MIDI (IDOR fix)
    midi_forbidden = client.get(f"/api/v1/reports/{rep_id}/midi", headers=headers_b)
    assert midi_forbidden.status_code == 403

    # Private audio playback security: unauthenticated -> 401, User B -> 403, User A -> 200
    audio_url = data["audio_url"]
    unauth_audio = client.get(audio_url)
    assert unauth_audio.status_code == 401
    idor_audio = client.get(audio_url, headers=headers_b)
    assert idor_audio.status_code == 403
    owner_audio = client.get(audio_url, headers=headers_a)
    assert owner_audio.status_code == 200
    tok_a = headers_a["Authorization"].split(" ", 1)[1]
    query_audio = client.get(f"{audio_url}?token={tok_a}")
    assert query_audio.status_code == 200

    # Path traversal rejected
    trav_res = client.get("/api/v1/voice/audio/..%5C..%5C.env")
    assert trav_res.status_code in (400, 404)
