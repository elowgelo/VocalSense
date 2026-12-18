import io
import math
import os
import re
import shutil
import struct
import subprocess
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import signal as sp_signal
from scipy.io import wavfile

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_NOTE_RE = re.compile(r"^([A-G](?:#|B)?)(-?\d+)$")


# Standard A4 = 440.0 Hz (configurable)
def freq_to_midi(freq_hz: float, tuning_hz: float = 440.0) -> float:
    if freq_hz <= 0 or tuning_hz <= 0:
        return 0.0
    return 69.0 + 12.0 * math.log2(freq_hz / tuning_hz)


def midi_to_freq(midi_num: float, tuning_hz: float = 440.0) -> float:
    return tuning_hz * (2.0 ** ((midi_num - 69.0) / 12.0))


def note_to_midi(note_str: str) -> int:
    clean = str(note_str or "").strip().upper()
    m = _NOTE_RE.match(clean)
    if not m:
        raise ValueError(f"Format nada tidak valid: {note_str}")
    name, oct_str = m.group(1), m.group(2)
    octave = int(oct_str)
    if name.endswith("B") and len(name) > 1 and name != "B":
        base_name = name[:-1]
        if base_name not in NOTE_NAMES:
            raise ValueError(f"Format nada tidak valid: {note_str}")
        idx = (NOTE_NAMES.index(base_name) - 1) % 12
    else:
        if name not in NOTE_NAMES:
            raise ValueError(f"Format nada tidak valid: {note_str}")
        idx = NOTE_NAMES.index(name)
    return (octave + 1) * 12 + idx


def midi_to_note_name(midi_num: int) -> str:
    note_idx = int(round(midi_num)) % 12
    octave = (int(round(midi_num)) // 12) - 1
    return f"{NOTE_NAMES[note_idx]}{octave}"


def freq_to_note_and_cents(freq_hz: float, tuning_hz: float = 440.0) -> Tuple[str, float]:
    if freq_hz <= 10.0:
        return ("--", 0.0)
    exact_midi = freq_to_midi(freq_hz, tuning_hz=tuning_hz)
    nearest_midi = int(round(exact_midi))
    cents_deviation = (exact_midi - nearest_midi) * 100.0
    note_name = midi_to_note_name(nearest_midi)
    return (note_name, round(cents_deviation, 1))


def classify_fach(lowest_note: str, highest_note: str) -> Dict[str, Any]:
    try:
        low_midi = note_to_midi(lowest_note)
        high_midi = note_to_midi(highest_note)
    except Exception:
        low_midi, high_midi = 48, 69  # C3 to A4

    semitones = max(0, high_midi - low_midi)
    mid_point = (low_midi + high_midi) / 2.0

    if mid_point < 54:
        fach = "Basso Profondo" if low_midi <= 40 else "Baritono Drammatico"
        category = "Bass / Baritone"
    elif mid_point < 63:
        if low_midi <= 45:
            fach = "Baritono Lirico"
            category = "Baritone"
        elif high_midi >= 69:
            fach = "Tenore Lirico"
            category = "Tenor"
        else:
            fach = "Tenor Spinto"
            category = "Tenor"
    elif mid_point < 70:
        if low_midi <= 53:
            fach = "Contralto"
            category = "Contralto"
        else:
            fach = "Mezzo Soprano"
            category = "Mezzo Soprano"
    else:
        if high_midi >= 84:
            fach = "Coloratura Soprano"
            category = "Soprano"
        elif high_midi >= 79:
            fach = "Soprano Leggero"
            category = "Soprano"
        else:
            fach = "Dramatic Soprano"
            category = "Soprano"

    return {
        "voice_type": fach,
        "category": category,
        "range_semitones": semitones,
        "lowest_note": lowest_note,
        "highest_note": highest_note,
        "lowest_freq_hz": round(midi_to_freq(low_midi), 1),
        "highest_freq_hz": round(midi_to_freq(high_midi), 1),
    }


def validate_audio_magic_bytes(data: bytes, filename: str = "") -> Tuple[bool, str]:
    if not data or len(data) < 12:
        return (False, "Ukuran berkas audio terlalu kecil atau kosong.")

    # WAV: RIFF....WAVE
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return (True, "audio/wav")

    # MP3: ID3 tag or MPEG ADTS frame sync (0xFFE0)
    if data[:3] == b"ID3":
        return (True, "audio/mpeg")
    if data[0] == 0xFF and (data[1] & 0xE0) == 0xE0:
        return (True, "audio/mpeg")

    # WebM / Matroska EBML header
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return (True, "audio/webm")

    # Ogg container
    if data[:4] == b"OggS":
        return (True, "audio/ogg")

    # M4A / MP4 ISO Base Media container (ftyp box)
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return (True, "audio/mp4")

    return (False, "Format audio tidak valid atau header berkas rusak. Harap gunakan format WAV, MP3, M4A, OGG, atau WebM.")


def _find_ffmpeg() -> Optional[str]:
    found = shutil.which("ffmpeg")
    if found:
        return found
    if os.name == "nt":
        winget_link = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\ffmpeg.exe")
        if os.path.exists(winget_link):
            return winget_link
    return None


def _pcm_to_float_mono(arr: np.ndarray) -> np.ndarray:
    if arr.ndim > 1:
        arr = arr.astype(np.float64).mean(axis=1)
    if np.issubdtype(arr.dtype, np.integer):
        if arr.dtype == np.uint8:
            mono = (arr.astype(np.float32) - 128.0) / 128.0
        else:
            info = np.iinfo(arr.dtype)
            scale = float(max(abs(info.min), info.max))
            mono = (arr.astype(np.float32) / scale)
    else:
        mono = arr.astype(np.float32, copy=False)
    return np.clip(mono, -1.0, 1.0).astype(np.float32, copy=False)


def decode_audio_bytes(
    data: bytes,
    filename: str = "",
    target_sr: int = 22050,
) -> Tuple[np.ndarray, int, float]:
    """
    Decodes raw audio bytes (WAV, WebM, MP3, M4A, Ogg) into mono float32 PCM at target_sr.
    Returns (samples_at_target_sr, original_sample_rate, duration_seconds).
    """
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        try:
            orig_sr, raw_arr = wavfile.read(io.BytesIO(data))
            if orig_sr > 0 and raw_arr.size > 0:
                mono = _pcm_to_float_mono(raw_arr)
                duration_sec = float(len(mono)) / float(orig_sr)
                if orig_sr != target_sr:
                    g = math.gcd(int(target_sr), int(orig_sr))
                    up = int(target_sr) // g
                    down = int(orig_sr) // g
                    mono = sp_signal.resample_poly(mono, up, down).astype(np.float32)
                return (mono, int(orig_sr), duration_sec)
        except Exception:
            pass  # Fall through to ffmpeg for non-PCM WAV codecs

    ffmpeg_bin = _find_ffmpeg()
    if not ffmpeg_bin:
        raise RuntimeError("Decoder FFmpeg tidak tersedia di server untuk format audio terkompresi.")

    cmd = [
        ffmpeg_bin,
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-f",
        "f32le",
        "-ac",
        "1",
        "-ar",
        str(target_sr),
        "pipe:1",
    ]
    proc = subprocess.run(cmd, input=data, capture_output=True, timeout=30)
    if proc.returncode != 0 or not proc.stdout:
        err_msg = proc.stderr.decode("utf-8", errors="ignore").strip()
        raise ValueError(f"Gagal mendekode berkas audio: {err_msg or 'berkas audio rusak atau kosong'}")

    samples = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    if samples.size == 0:
        raise ValueError("Berkas audio tidak memiliki sampel suara.")
    duration_sec = float(samples.size) / float(target_sr)
    return (samples, int(target_sr), duration_sec)


def _yin_frame_pitch(
    frame: np.ndarray,
    sr: int,
    tau_min: int,
    tau_max: int,
    threshold: float = 0.15,
) -> float:
    """
    SDD 2.4.1 YIN + CMNDF + Parabolic Interpolation for a single audio frame.
    """
    w_half = frame.shape[0] // 2
    if w_half <= tau_max:
        return 0.0

    x_head = frame[:w_half]
    # FFT-accelerated cross-correlation r(tau) = sum_{j=0}^{W-1} x_j * x_{j+tau}
    n_fft = 1 << (frame.shape[0] * 2 - 1).bit_length()
    fft_full = np.fft.rfft(frame, n=n_fft)
    fft_head = np.fft.rfft(x_head, n=n_fft)
    acf = np.fft.irfft(fft_full * np.conj(fft_head), n=n_fft)[: tau_max + 1]

    # Cumulative energy terms for x[0:W] and sliding x[tau:tau+W]
    e_head = float(np.dot(x_head, x_head))
    sq = frame * frame
    csum = np.concatenate(([0.0], np.cumsum(sq, dtype=np.float64)))
    taus = np.arange(tau_max + 1)
    e_tail = csum[taus + w_half] - csum[taus]

    diff = e_head + e_tail - 2.0 * acf
    diff = np.maximum(diff, 0.0)

    # CMNDF: d'(tau) = d(tau) * tau / sum_{j=1}^{tau} d(j)
    cmndf = np.ones(tau_max + 1, dtype=np.float64)
    running_sum = np.cumsum(diff[1:], dtype=np.float64)
    valid = running_sum > 1e-12
    idx_1_to_max = np.arange(1, tau_max + 1, dtype=np.float64)
    cmndf[1:][valid] = diff[1:][valid] * idx_1_to_max[valid] / running_sum[valid]

    # Absolute threshold search for first dip below threshold
    tau = tau_min
    best_tau = -1
    while tau < tau_max:
        if cmndf[tau] < threshold:
            while tau + 1 < tau_max and cmndf[tau + 1] < cmndf[tau]:
                tau += 1
            best_tau = tau
            break
        tau += 1

    if best_tau == -1:
        sub = cmndf[tau_min:tau_max]
        if sub.size == 0:
            return 0.0
        rel_idx = int(np.argmin(sub))
        if sub[rel_idx] >= 0.28:
            return 0.0
        best_tau = tau_min + rel_idx

    # Parabolic interpolation around best_tau
    if 1 <= best_tau < tau_max:
        s0 = cmndf[best_tau - 1]
        s1 = cmndf[best_tau]
        s2 = cmndf[best_tau + 1]
        denom = 2.0 * (s0 - 2.0 * s1 + s2)
        if abs(denom) > 1e-12:
            shift = (s0 - s2) / denom
            if abs(shift) <= 1.0:
                better_tau = best_tau + shift
            else:
                better_tau = float(best_tau)
        else:
            better_tau = float(best_tau)
    else:
        better_tau = float(best_tau)

    if better_tau <= 0:
        return 0.0
    freq = float(sr) / better_tau
    if freq < 65.0 or freq > 1150.0:
        return 0.0
    return freq


def _median_filter_voiced(f0_arr: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    """Apply median filter only within contiguous voiced runs to preserve silence boundaries."""
    out = f0_arr.copy()
    n = out.shape[0]
    i = 0
    while i < n:
        if out[i] > 0:
            j = i
            while j < n and out[j] > 0:
                j += 1
            if j - i >= kernel_size:
                out[i:j] = sp_signal.medfilt(out[i:j], kernel_size=kernel_size)
            i = j
        else:
            i += 1
    return out


def _unvoiced_response(duration_sec: float, orig_sr: int, waveform_peaks: List[float]) -> Dict[str, Any]:
    """Return honest all-zero response when no sustained vocal phonation is detected."""
    return {
        "voiced_detected": False,
        "duration_seconds": round(duration_sec, 2),
        "sample_rate": int(orig_sr),
        "avg_pitch_cents": 0.0,
        "notes_detected": "",
        "metrics": {
            "overall_score": 0.0,
            "pitch_accuracy": 0.0,
            "stability": 0.0,
            "vibrato": 0.0,
            "resonance": 0.0,
            "breath_support": 0.0,
            "resonance_chest_pct": 0.0,
            "resonance_mask_pct": 0.0,
            "resonance_head_pct": 0.0,
            "vibrato_rate_hz": 0.0,
            "vibrato_extent_cents": 0.0,
            "in_tune_percentage": 0.0,
            "flat_notes_count": 0,
            "sharp_notes_count": 0,
        },
        "piano_roll": [],
        "anomalies": [],
        "recommendations": [
            {
                "title": "Sinyal Vokal Tidak Terdeteksi",
                "description": "Vokal bernyanyi tidak terdeteksi dengan jelas. Harap bernyanyi lebih dekat ke mikrofon di ruangan hening.",
            }
        ],
        "acoustic_meta": {
            "voiced_detected": False,
            "median_f0_hz": 0.0,
            "voiced_seconds": 0.0,
            "jitter_pct": 0.0,
            "shimmer_pct": 0.0,
            "vibrato_rate_hz": 0.0,
            "vibrato_extent_cents": 0.0,
            "resonance_chest_pct": 0.0,
            "resonance_mask_pct": 0.0,
            "resonance_head_pct": 0.0,
            "avg_pitch_cents": 0.0,
            "waveform_peaks": waveform_peaks,
        },
    }


def analyze_audio_signal(
    samples: np.ndarray,
    analysis_sr: int = 22050,
    orig_sr: int = 44100,
    tolerance_cents: float = 20.0,
    tuning_hz: float = 440.0,
    fft_window_size: int = 2048,
    hop_size: int = 512,
) -> Dict[str, Any]:
    """
    Full real-signal DSP pipeline per SDD Chapter 2.4:
    - YIN CMNDF F0 tracking
    - MIDI & Cents deviation + note segmentation
    - Vibrato rate (5-7 Hz) & extent via detrended F0 FFT
    - 3-band FFT Resonance Balance (Chest 100-400Hz, Mask 400-2000Hz, Head 2000-5000Hz)
    - Sustain Stability, Jitter, Shimmer, & RMS Breath Support
    """
    samples = np.asarray(samples, dtype=np.float32)
    duration_sec = float(samples.size) / float(max(1, analysis_sr))

    # Real 64-bar waveform peaks
    waveform_peaks: List[float] = []
    if samples.size > 0:
        chunks = np.array_split(np.abs(samples), 64)
        waveform_peaks = [
            round(float(np.max(c)) if c.size > 0 else 0.0, 4) for c in chunks
        ]
    else:
        waveform_peaks = [0.0] * 64

    # Scale window & hop to analysis_sr (approx 46ms window, 11.6ms hop at 22050 Hz)
    if analysis_sr <= 24000:
        win_len = max(1024, int(fft_window_size // 2))
        hop_len = max(128, int(hop_size // 2))
    else:
        win_len = max(1024, int(fft_window_size))
        hop_len = max(256, int(hop_size))

    if samples.size < win_len:
        pad = win_len - samples.size
        samples_padded = np.pad(samples, (0, pad))
    else:
        samples_padded = samples

    num_frames = 1 + max(0, (samples_padded.size - win_len) // hop_len)
    strides = (samples_padded.strides[0] * hop_len, samples_padded.strides[0])
    frames = np.lib.stride_tricks.as_strided(
        samples_padded, shape=(num_frames, win_len), strides=strides
    ).copy()

    frame_rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
    frame_db = 20.0 * np.log10(np.maximum(frame_rms, 1e-7))

    noise_floor_db = float(np.percentile(frame_db, 10)) if frame_db.size > 0 else -60.0
    noise_floor_clamped = max(-58.0, min(-36.0, noise_floor_db))
    gate_db = max(-45.0, min(-28.0, noise_floor_clamped + 8.0))

    tau_min = max(2, int(analysis_sr / 1150.0))
    tau_max = min(win_len // 2 - 1, int(analysis_sr / 65.0))

    f0_arr = np.zeros(num_frames, dtype=np.float64)
    for k in range(num_frames):
        if frame_db[k] >= gate_db and frame_rms[k] >= 0.003:
            f0_arr[k] = _yin_frame_pitch(frames[k], analysis_sr, tau_min, tau_max, threshold=0.15)

    f0_arr = _median_filter_voiced(f0_arr, kernel_size=5)

    voiced_mask = f0_arr > 0.0
    voiced_indices = np.where(voiced_mask)[0]
    frame_dur = float(hop_len) / float(analysis_sr)
    voiced_seconds = round(float(voiced_indices.size) * frame_dur, 2)

    # Honest zero response when no sustained vocal phonation is detected (filters out sporadic noise blips)
    if voiced_indices.size < 15 or voiced_seconds < 0.40:
        return _unvoiced_response(duration_sec, orig_sr, waveform_peaks)

    # --- SDD 2.4.2 & 2.4.3 MIDI & Cents ---
    exact_midi_arr = np.zeros(num_frames, dtype=np.float64)
    exact_midi_arr[voiced_mask] = 69.0 + 12.0 * np.log2(f0_arr[voiced_mask] / tuning_hz)
    nearest_midi_arr = np.round(exact_midi_arr).astype(np.int32)
    cents_arr = np.zeros(num_frames, dtype=np.float64)
    cents_arr[voiced_mask] = (exact_midi_arr[voiced_mask] - nearest_midi_arr[voiced_mask]) * 100.0

    voiced_abs_cents = np.abs(cents_arr[voiced_mask])
    in_tune_frames = int(np.sum(voiced_abs_cents <= tolerance_cents))
    pitch_accuracy = round((in_tune_frames / float(voiced_indices.size)) * 100.0, 1)
    avg_pitch_cents = round(float(np.mean(voiced_abs_cents)), 1)
    median_f0_hz = round(float(np.median(f0_arr[voiced_mask])), 1)

    # --- Segment contiguous voiced frames into Piano Roll notes ---
    piano_roll: List[Dict[str, Any]] = []
    seg_start = None
    seg_frames: List[int] = []

    def _flush_segment(s_idx: int, idx_list: List[int]):
        if len(idx_list) * frame_dur < 0.08:
            return
        seg_midis = exact_midi_arr[idx_list]
        seg_f0s = f0_arr[idx_list]
        med_midi_int = int(round(float(np.median(seg_midis))))
        mean_cents = float(np.mean((seg_midis - med_midi_int) * 100.0))
        mean_hz = float(np.mean(seg_f0s))
        note_name = midi_to_note_name(med_midi_int)
        start_t = round(s_idx * frame_dur, 2)
        dur_t = round(len(idx_list) * frame_dur, 2)
        status = (
            "in_tune"
            if abs(mean_cents) <= tolerance_cents
            else ("flat" if mean_cents < 0 else "sharp")
        )
        register = "Chest" if mean_hz < 261.63 else ("Mixed" if mean_hz < 523.25 else "Head")
        piano_roll.append(
            {
                "note": note_name,
                "midi": med_midi_int,
                "midiNote": med_midi_int,
                "start": start_t,
                "startTime": start_t,
                "duration": dur_t,
                "cents": round(mean_cents, 1),
                "freq": round(mean_hz, 2),
                "status": status,
                "register": register,
                "_frame_indices": idx_list,
            }
        )

    # Vibrato-smoothed MIDI contour (~0.18s window) for accurate note segmentation:
    # preserves wide 5-7 Hz vibrato inside a single note while cleanly splitting half-step melody moves.
    frame_rate = float(analysis_sr) / float(hop_len)
    seg_smooth_win = max(5, int(round(0.18 * frame_rate)))
    if seg_smooth_win % 2 == 0:
        seg_smooth_win += 1
    smooth_midi_arr = exact_midi_arr.copy()
    _i = 0
    while _i < num_frames:
        if voiced_mask[_i]:
            _j = _i
            while _j < num_frames and voiced_mask[_j]:
                _j += 1
            run = exact_midi_arr[_i:_j]
            if run.size >= 3:
                w = min(seg_smooth_win, run.size if run.size % 2 == 1 else max(3, run.size - 1))
                pad = w // 2
                ker = np.ones(w, dtype=np.float64) / float(w)
                smooth_midi_arr[_i:_j] = np.convolve(np.pad(run, (pad, pad), mode="edge"), ker, mode="valid")
            _i = _j
        else:
            _i += 1
    smooth_nearest_midi_arr = np.round(smooth_midi_arr).astype(np.int32)

    for k in range(num_frames):
        if voiced_mask[k]:
            if seg_start is None:
                seg_start = k
                seg_frames = [k]
            else:
                anchor_midi = int(round(float(np.median(smooth_midi_arr[seg_frames[-5:]]))))
                same_note = (
                    (
                        int(smooth_nearest_midi_arr[k]) == anchor_midi
                        or abs(float(smooth_midi_arr[k]) - anchor_midi) <= 0.55
                    )
                    and (k - seg_frames[-1]) <= 2
                )
                if same_note:
                    seg_frames.append(k)
                else:
                    _flush_segment(seg_start, seg_frames)
                    seg_start = k
                    seg_frames = [k]
        else:
            if seg_start is not None and (k - seg_frames[-1]) > 2:
                _flush_segment(seg_start, seg_frames)
                seg_start = None
                seg_frames = []
    if seg_start is not None:
        _flush_segment(seg_start, seg_frames)

    # If no contiguous note >= 80ms survived segmentation, input was only transient noise/clicks
    if not piano_roll:
        return _unvoiced_response(duration_sec, orig_sr, waveform_peaks)

    flat_count = sum(1 for n in piano_roll if n["status"] == "flat")
    sharp_count = sum(1 for n in piano_roll if n["status"] == "sharp")
    anomalies = extract_vocal_anomalies(piano_roll, tolerance_cents=tolerance_cents)

    # --- SDD 2.4.4 Real Vibrato Rate & Extent + SDD 2.4.6 Stability / Jitter / Shimmer ---
    frame_rate = float(analysis_sr) / float(hop_len)
    min_vib_frames = max(12, int(0.45 * frame_rate))

    vib_rates: List[float] = []
    vib_extents: List[float] = []
    drift_stds: List[float] = []
    drift_weights: List[float] = []
    jitter_vals: List[float] = []
    shimmer_vals: List[float] = []

    for seg in piano_roll:
        idxs = seg["_frame_indices"]
        if len(idxs) < 4:
            continue
        seg_f0 = f0_arr[idxs]
        seg_rms = frame_rms[idxs]
        seg_midi = exact_midi_arr[idxs]
        rel_cents = (seg_midi - float(np.median(seg_midi))) * 100.0

        # Frame-to-frame jitter & shimmer inside sustained note
        f0_diff = np.abs(np.diff(seg_f0)) / np.maximum(seg_f0[:-1], 1e-6) * 100.0
        rms_diff = np.abs(np.diff(seg_rms)) / np.maximum(seg_rms[:-1], 1e-6) * 100.0
        jitter_vals.extend(f0_diff.tolist())
        shimmer_vals.extend(rms_diff.tolist())

        # Trim natural vocal attack/release edges (~12%) before measuring sustained stability
        if len(rel_cents) >= 10:
            edge_trim = max(1, int(round(len(rel_cents) * 0.12)))
            core_cents = rel_cents[edge_trim:-edge_trim]
        else:
            core_cents = rel_cents

        # Detrend slow drift (~0.25s moving average) with edge padding (no zero-pad distortion)
        smooth_win = max(3, int(round(0.25 * frame_rate)))
        if smooth_win % 2 == 0:
            smooth_win += 1
        if len(rel_cents) >= min_vib_frames:
            kernel = np.ones(smooth_win, dtype=np.float64) / smooth_win
            pad_w = smooth_win // 2
            padded = np.pad(rel_cents, (pad_w, pad_w), mode="edge")
            trend = np.convolve(padded, kernel, mode="valid")
            detrended = rel_cents - trend
            trend_core = trend[edge_trim:-edge_trim] if len(rel_cents) >= 10 else trend
            mad_sigma = 1.4826 * float(np.median(np.abs(trend_core - float(np.median(trend_core)))))
            drift_stds.append(mad_sigma)
            drift_weights.append(float(len(idxs)))

            # Spectral check for LFO vibrato in [3.8, 9.0] Hz
            n_fft_vib = max(256, 1 << (len(detrended) * 4 - 1).bit_length())
            win_vib = np.hanning(len(detrended))
            spec_vib = np.abs(np.fft.rfft(detrended * win_vib, n=n_fft_vib)) ** 2
            freqs_vib = np.fft.rfftfreq(n_fft_vib, d=1.0 / frame_rate)

            band_mask = (freqs_vib >= 3.8) & (freqs_vib <= 9.0)
            total_power = float(np.sum(spec_vib[freqs_vib >= 1.5]))
            if np.any(band_mask) and total_power > 1e-9:
                band_spec = spec_vib[band_mask]
                band_freqs = freqs_vib[band_mask]
                peak_idx = int(np.argmax(band_spec))
                dom_freq = float(band_freqs[peak_idx])
                band_power = float(np.sum(band_spec))
                extent_c = float(np.percentile(np.abs(detrended), 92) * 1.15)
                if (band_power / total_power) >= 0.30 and extent_c >= 12.0:
                    vib_rates.append(dom_freq)
                    vib_extents.append(extent_c)
        else:
            mad_sigma = 1.4826 * float(np.median(np.abs(core_cents - float(np.median(core_cents)))))
            drift_stds.append(mad_sigma)
            drift_weights.append(float(len(idxs)))

    if not drift_stds:
        voiced_c = cents_arr[voiced_mask]
        drift_stds.append(1.4826 * float(np.median(np.abs(voiced_c - float(np.median(voiced_c))))))
        drift_weights.append(1.0)

    jitter_pct = round(float(np.mean(jitter_vals)) if jitter_vals else 0.0, 2)
    shimmer_pct = round(float(np.mean(shimmer_vals)) if shimmer_vals else 0.0, 2)

    sigma_cents = float(np.average(drift_stds, weights=drift_weights))
    drift_score = max(0.0, min(100.0, 100.0 - sigma_cents * 1.4))
    jitter_score = max(0.0, min(100.0, 100.0 - max(0.0, jitter_pct - 0.35) * 18.0))
    stability = round(max(0.0, min(100.0, drift_score * 0.75 + jitter_score * 0.25)), 1)

    if vib_rates:
        vibrato_rate_hz = round(float(np.mean(vib_rates)), 2)
        vibrato_extent_cents = round(float(np.mean(vib_extents)), 1)
        # Ideal: 5.0-7.0 Hz, extent 25-100 cents
        rate_penalty = 0.0
        if vibrato_rate_hz < 5.0:
            rate_penalty = (5.0 - vibrato_rate_hz) * 12.0
        elif vibrato_rate_hz > 7.0:
            rate_penalty = (vibrato_rate_hz - 7.0) * 12.0
        ext_penalty = 0.0
        if vibrato_extent_cents < 25.0:
            ext_penalty = (25.0 - vibrato_extent_cents) * 0.5
        elif vibrato_extent_cents > 100.0:
            ext_penalty = (vibrato_extent_cents - 100.0) * 0.4
        vibrato_score = round(max(35.0, min(98.0, 95.0 - rate_penalty - ext_penalty)), 1)
    else:
        vibrato_rate_hz = 0.0
        vibrato_extent_cents = round(float(np.std(cents_arr[voiced_mask])), 1)
        # Honest straight-tone score (penalized if shaky)
        vibrato_score = round(max(30.0, min(78.0, 78.0 - sigma_cents * 1.2)), 1)

    # (jitter_pct and shimmer_pct already computed above for stability weighting)

    # --- SDD 2.4.5 Real 3-Band FFT Resonance Balance (100-400, 400-2000, 2000-5000 Hz) ---
    voiced_frames_mat = frames[voiced_mask].astype(np.float64)
    hann = np.hanning(win_len)
    power_spec = np.mean(np.abs(np.fft.rfft(voiced_frames_mat * hann, axis=1)) ** 2, axis=0)
    spec_freqs = np.fft.rfftfreq(win_len, d=1.0 / float(analysis_sr))

    e_chest = float(np.sum(power_spec[(spec_freqs >= 100.0) & (spec_freqs < 400.0)]))
    e_mask = float(np.sum(power_spec[(spec_freqs >= 400.0) & (spec_freqs < 2000.0)]))
    e_head = float(np.sum(power_spec[(spec_freqs >= 2000.0) & (spec_freqs <= 5000.0)]))
    e_total_3 = e_chest + e_mask + e_head

    if e_total_3 > 1e-12:
        chest_pct = round((e_chest / e_total_3) * 100.0, 1)
        mask_pct = round((e_mask / e_total_3) * 100.0, 1)
        head_pct = round(max(0.0, 100.0 - chest_pct - mask_pct), 1)
    else:
        chest_pct, mask_pct, head_pct = 0.0, 0.0, 0.0

    # Resonance quality: harmonic vocal core (100-4200Hz) ratio vs broadband + spectral peakness
    e_all = float(np.sum(power_spec[spec_freqs >= 50.0]))
    e_core = float(np.sum(power_spec[(spec_freqs >= 100.0) & (spec_freqs <= 4200.0)]))
    core_ratio = (e_core / e_all) if e_all > 1e-12 else 0.0
    # Spectral flatness penalty (pure noise has high flatness ~0.4-1.0, pitched voice has low flatness <0.15)
    pos_spec = power_spec[spec_freqs >= 80.0] + 1e-12
    geo_mean = float(np.exp(np.mean(np.log(pos_spec))))
    arith_mean = float(np.mean(pos_spec))
    flatness = min(1.0, geo_mean / max(arith_mean, 1e-12))
    if flatness >= 0.35:
        return _unvoiced_response(duration_sec, orig_sr, waveform_peaks)
    harmonic_clarity = max(0.0, 1.0 - flatness * 1.4)
    resonance_score = round(
        max(0.0, min(98.0, (core_ratio * 58.0 + harmonic_clarity * 40.0))), 1
    )

    # --- SDD 2.4.6 Real Breath Support (100 - delta_RMS_dB * 3.0) ---
    voiced_db = frame_db[voiced_mask]
    delta_rms_db = float(np.std(voiced_db)) if voiced_db.size > 1 else 0.0
    breath_support = round(max(0.0, min(100.0, 100.0 - delta_rms_db * 3.0)), 1)

    overall_score = round(
        pitch_accuracy * 0.35
        + stability * 0.25
        + vibrato_score * 0.15
        + resonance_score * 0.15
        + breath_support * 0.10,
        1,
    )

    # Clean internal _frame_indices before serializing piano_roll
    clean_piano_roll = [
        {k: v for k, v in item.items() if k != "_frame_indices"} for item in piano_roll
    ]
    notes_detected_str = ", ".join(dict.fromkeys(n["note"] for n in clean_piano_roll[:16]))

    recommendations: List[Dict[str, str]] = []
    if anomalies:
        deviant_notes = list(dict.fromkeys(a["note"] for a in anomalies))[:3]
        notes_str = ", ".join(deviant_notes)
        recommendations.append(
            {
                "title": f"Koreksi Intonasi ({notes_str})",
                "description": f"Fokus pada kestabilan nada {notes_str} (rata-rata deviasi ±{avg_pitch_cents:.1f} sen) dengan latihan tempo lambat.",
            }
        )
    if breath_support < 75.0:
        recommendations.append(
            {
                "title": "Kontrol Tekanan Diafragma",
                "description": f"Fluktuasi dinamika mencapai ±{delta_rms_db:.1f} dB. Latih penahanan aliran napas konstan pada frasa panjang.",
            }
        )
    if vibrato_rate_hz > 0.0 and (vibrato_rate_hz < 5.0 or vibrato_rate_hz > 7.0):
        recommendations.append(
            {
                "title": "Penyeimbangan Laju Vibrato",
                "description": f"Laju vibrato terukur {vibrato_rate_hz:.1f} Hz (ideal 5.0–7.0 Hz). Rilekskan pangkal lidah dan laring.",
            }
        )
    if not recommendations:
        recommendations.append(
            {
                "title": "Pertahankan Konsistensi Vokal",
                "description": "Intonasi dan kontrol napas berada pada rentang optimal. Lanjutkan ke latihan interval dan kelincahan oktaf.",
            }
        )

    return {
        "voiced_detected": True,
        "duration_seconds": round(duration_sec, 2),
        "sample_rate": int(orig_sr),
        "avg_pitch_cents": avg_pitch_cents,
        "notes_detected": notes_detected_str,
        "metrics": {
            "overall_score": overall_score,
            "pitch_accuracy": pitch_accuracy,
            "stability": stability,
            "vibrato": vibrato_score,
            "resonance": resonance_score,
            "breath_support": breath_support,
            "resonance_chest_pct": chest_pct,
            "resonance_mask_pct": mask_pct,
            "resonance_head_pct": head_pct,
            "vibrato_rate_hz": vibrato_rate_hz,
            "vibrato_extent_cents": vibrato_extent_cents,
            "in_tune_percentage": pitch_accuracy,
            "flat_notes_count": flat_count,
            "sharp_notes_count": sharp_count,
        },
        "piano_roll": clean_piano_roll,
        "anomalies": anomalies,
        "recommendations": recommendations,
        "acoustic_meta": {
            "voiced_detected": True,
            "median_f0_hz": median_f0_hz,
            "voiced_seconds": voiced_seconds,
            "jitter_pct": jitter_pct,
            "shimmer_pct": shimmer_pct,
            "vibrato_rate_hz": vibrato_rate_hz,
            "vibrato_extent_cents": vibrato_extent_cents,
            "resonance_chest_pct": chest_pct,
            "resonance_mask_pct": mask_pct,
            "resonance_head_pct": head_pct,
            "avg_pitch_cents": avg_pitch_cents,
            "waveform_peaks": waveform_peaks,
        },
    }


def compute_vocal_pillars(
    duration: float,
    notes: Optional[List[Dict[str, Any]]] = None,
    tolerance_cents: float = 20.0,
) -> Dict[str, Any]:
    """
    Computes vocal pillars from client-supplied note sequence ONLY when no raw audio file is present.
    Never invents fake Grade-A defaults when notes is empty.
    """
    if not notes:
        return {
            "overall_score": 0.0,
            "pitch_accuracy": 0.0,
            "stability": 0.0,
            "vibrato": 0.0,
            "resonance": 0.0,
            "breath_support": 0.0,
            "resonance_chest_pct": 0.0,
            "resonance_mask_pct": 0.0,
            "resonance_head_pct": 0.0,
            "vibrato_rate_hz": 0.0,
            "vibrato_extent_cents": 0.0,
            "in_tune_percentage": 0.0,
            "flat_notes_count": 0,
            "sharp_notes_count": 0,
        }

    total_notes = len(notes)
    in_tune_count = 0
    flat_count = 0
    sharp_count = 0
    deviations = []

    for n in notes:
        cents_val = float(n.get("cents", 0.0))
        dev = abs(cents_val)
        deviations.append(dev)
        if dev <= tolerance_cents:
            in_tune_count += 1
        elif cents_val < -tolerance_cents:
            flat_count += 1
        else:
            sharp_count += 1

    pitch_acc = round((in_tune_count / max(1, total_notes)) * 100.0, 1)
    sigma_c = float(np.std(deviations)) if len(deviations) > 1 else float(deviations[0])
    stability = round(max(0.0, min(100.0, 100.0 - (sigma_c * 2.5))), 1)
    vibrato = 0.0
    resonance = 0.0
    breath = 0.0

    overall = round(pitch_acc * 0.60 + stability * 0.40, 1)

    return {
        "overall_score": overall,
        "pitch_accuracy": pitch_acc,
        "stability": stability,
        "vibrato": vibrato,
        "resonance": resonance,
        "breath_support": breath,
        "resonance_chest_pct": 0.0,
        "resonance_mask_pct": 0.0,
        "resonance_head_pct": 0.0,
        "vibrato_rate_hz": 0.0,
        "vibrato_extent_cents": 0.0,
        "in_tune_percentage": pitch_acc,
        "flat_notes_count": flat_count,
        "sharp_notes_count": sharp_count,
    }


def generate_midi_file(notes: List[Dict[str, Any]], tempo_bpm: int = 120) -> bytes:
    """
    Generates a Standard MIDI file (Format 0, 1 track) containing the given notes.
    Each note: {"note": "C4", "start"/"startTime": 0.0, "duration"/"dur": 1.0, "velocity": 100}
    """
    out = io.BytesIO()
    ticks_per_beat = 480
    out.write(b"MThd")
    out.write(struct.pack(">IHHH", 6, 0, 1, ticks_per_beat))

    track_events = io.BytesIO()
    us_per_beat = int(60_000_000 / tempo_bpm)
    track_events.write(b"\x00\xFF\x51\x03" + struct.pack(">I", us_per_beat)[1:])

    events = []
    seconds_per_tick = 60.0 / (tempo_bpm * ticks_per_beat)

    for n in notes:
        note_name = n.get("note", "C4")
        try:
            midi_num = max(0, min(127, note_to_midi(note_name)))
        except ValueError:
            continue
        start_sec = float(n.get("startTime", n.get("start", 0.0)))
        dur_sec = float(n.get("duration", n.get("dur", 0.5)))
        vel = max(1, min(127, int(n.get("velocity", 96))))

        start_tick = max(0, int(start_sec / seconds_per_tick))
        end_tick = start_tick + max(1, int(dur_sec / seconds_per_tick))

        events.append((start_tick, 0x90, midi_num, vel))
        events.append((end_tick, 0x80, midi_num, 0))

    events.sort(key=lambda x: (x[0], 0 if x[1] == 0x80 else 1))

    current_tick = 0
    for tick, status, midi_num, vel in events:
        delta = max(0, tick - current_tick)
        current_tick = tick

        val = delta
        buffer = val & 0x7F
        bytes_list = []
        val >>= 7
        while val > 0:
            bytes_list.append((val & 0x7F) | 0x80)
            val >>= 7
        bytes_list.reverse()
        bytes_list.append(buffer)
        for b in bytes_list:
            track_events.write(bytes([b]))

        track_events.write(bytes([status, midi_num, vel]))

    track_events.write(b"\x00\xFF\x2F\x00")
    track_bytes = track_events.getvalue()
    out.write(b"MTrk")
    out.write(struct.pack(">I", len(track_bytes)))
    out.write(track_bytes)

    return out.getvalue()


def extract_vocal_anomalies(
    notes: List[Dict[str, Any]],
    tolerance_cents: float = 20.0,
) -> List[Dict[str, Any]]:
    if not notes:
        return []

    raw_anomalies = []
    for n in notes:
        cents = float(n.get("cents", 0.0))
        if abs(cents) > tolerance_cents:
            start = float(n.get("startTime", n.get("start", 0.0)))
            dur = float(n.get("duration", n.get("dur", 0.1)))
            note_name = n.get("note", "C4")
            raw_anomalies.append(
                {
                    "timestamp": round(start, 2),
                    "duration": round(dur, 2),
                    "note": note_name,
                    "cents": round(cents, 1),
                    "type": "flat" if cents < 0 else "sharp",
                }
            )

    if not raw_anomalies:
        return []

    raw_anomalies.sort(key=lambda x: x["timestamp"])

    clustered = []
    for d in raw_anomalies:
        if not clustered:
            clustered.append(d)
        else:
            last = clustered[-1]
            last_end = last["timestamp"] + last.get("duration", 0.1)
            gap = d["timestamp"] - last_end
            if gap < 0.25 and (last["note"] == d["note"] or (d["timestamp"] - last["timestamp"] < 0.45)):
                if d.get("duration", 0) > last.get("duration", 0) or abs(d["cents"]) > abs(last["cents"]):
                    clustered[-1] = d
            else:
                clustered.append(d)

    result = []
    for item in clustered:
        c = item["cents"]
        note = item["note"]
        t = item["timestamp"]
        if c < 0:
            feedback = f"Pitch melorot {abs(round(c))} sen pada nada {note} akibat pelepasan nafas diafragma mendadak."
        else:
            feedback = f"Pitch melambung {round(c)} sen pada nada {note} melebihi target akibat penekanan pita suara berlebih."
        result.append(
            {
                "timestamp": t,
                "note": note,
                "cents": c,
                "type": "flat" if c < 0 else "sharp",
                "feedback": feedback,
            }
        )

    return result
