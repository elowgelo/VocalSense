/**
 * pitch.js - In-browser pitch detection & music theory utilities (ES Module for Vue 3)
 * Algorithm: McLeod Pitch Method (MPM) / Normalized Square Difference Function (NSDF)
 */

export const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];

/**
 * Detect pitch from a Float32Array audio buffer using Normalized Square Difference Function (NSDF / McLeod Pitch Method).
 * Returns { freq, clarity, rms } where freq is in Hz (-1 if unvoiced) and clarity is the real NSDF peak correlation (0..1).
 */
export function detectPitchWithMetrics(buffer, sampleRate, minClarity = 0.65) {
  const SIZE = buffer.length;
  // Rentang frekuensi vokal manusia: ~75 Hz (D#2 / deep bass) sampai ~1150 Hz (D6)
  // Membatasi batas bawah ke 75 Hz menyaring dengung listrik AC 50/60 Hz dan getaran meja
  const minPeriod = Math.floor(sampleRate / 1150);
  const maxPeriod = Math.floor(sampleRate / 75);

  // RMS silence gate (-44 dB approx untuk menangkap vokal murni tanpa hembusan nafas/noise)
  let rms = 0;
  for (let i = 0; i < SIZE; i++) rms += buffer[i] * buffer[i];
  rms = Math.sqrt(rms / SIZE);
  if (rms < 0.006) return { freq: -1, clarity: 0, rms }; // Abaikan noise latar di bawah -44 dBFS

  // Pre-emphasis filter (boost harmonics, suppress rumble)
  const preemph = new Float32Array(SIZE);
  preemph[0] = buffer[0];
  for (let i = 1; i < SIZE; i++) {
    preemph[i] = buffer[i] - 0.97 * buffer[i - 1];
  }
  const workBuf = preemph;

  // Normalized Square Difference Function (NSDF)
  const nsdf = new Float32Array(maxPeriod + 2);
  for (let tau = minPeriod; tau <= maxPeriod; tau++) {
    let acf = 0;
    let m = 0;
    const len = SIZE - tau;
    for (let i = 0; i < len; i++) {
      const a = workBuf[i];
      const b = workBuf[i + tau];
      acf += a * b;
      m += (a * a) + (b * b);
    }
    nsdf[tau] = m > 0 ? (2 * acf) / m : 0;
  }

  // Cari puncak lokal pertama yang melampaui ambang batas kepercayaan
  const peaks = [];
  for (let tau = minPeriod + 1; tau < maxPeriod; tau++) {
    if (nsdf[tau] > nsdf[tau - 1] && nsdf[tau] >= nsdf[tau + 1]) {
      if (nsdf[tau] > 0.55) {
        peaks.push({ tau, score: nsdf[tau] });
      }
    }
  }

  if (peaks.length === 0) return { freq: -1, clarity: 0, rms };

  // Temukan nilai puncak tertinggi
  let maxScore = 0;
  for (const p of peaks) {
    if (p.score > maxScore) maxScore = p.score;
  }

  // Pilih puncak pertama yang memenuhi kriteria 85% dari maxScore
  const cutoff = maxScore * 0.85;
  let chosenPeak = null;
  for (const p of peaks) {
    if (p.score >= cutoff) {
      chosenPeak = p;
      break;
    }
  }

  // Ambang batas kejelasan harmonik (Voicing threshold)
  // Nilai 0.65 memastikan hanya fonasi vokal musikal bernada yang lolos, menolak gesekan nafas, plosif, dan desis
  if (!chosenPeak || chosenPeak.score < minClarity) return { freq: -1, clarity: chosenPeak ? chosenPeak.score : 0, rms };

  // Parabolic interpolation di sekitar chosenPeak.tau
  const t = chosenPeak.tau;
  const alpha = nsdf[t - 1];
  const beta = nsdf[t];
  const gamma = nsdf[t + 1];
  const delta = (gamma - alpha) / (2 * (2 * beta - alpha - gamma) || 1);
  const refinedPeriod = t + delta;

  const freq = sampleRate / refinedPeriod;
  if (freq < 75 || freq > 1150) return { freq: -1, clarity: 0, rms };
  return { freq, clarity: Math.max(0, Math.min(1, chosenPeak.score)), rms };
}

/**
 * Detect pitch from a Float32Array audio buffer using Normalized Square Difference Function (NSDF / McLeod Pitch Method).
 * Significantly more robust against octave hopping (prevents double octave error / halving) and accurate in real-world mic noise.
 * Returns frequency in Hz, or -1 if no clear pitch found.
 */
export function detectPitch(buffer, sampleRate, minClarity = 0.65) {
  return detectPitchWithMetrics(buffer, sampleRate, minClarity).freq;
}

/**
 * Compute real harmonic-to-total spectral energy purity (%) around F0..6*F0 from Web Audio float FFT data (dB).
 */
export function computeHarmonicPurity(fftDbData, sampleRate, fftSize, fundamentalHz) {
  if (!fftDbData || !fftDbData.length || !fundamentalHz || fundamentalHz <= 0) return 0;
  const binHz = sampleRate / fftSize;
  const minBin = Math.max(1, Math.floor(75 / binHz));
  const maxBin = Math.min(fftDbData.length - 1, Math.ceil(5000 / binHz));

  const harmonicBins = new Uint8Array(fftDbData.length);
  for (let h = 1; h <= 6; h++) {
    const centerBin = Math.round((fundamentalHz * h) / binHz);
    if (centerBin > maxBin) break;
    for (let offset = -1; offset <= 1; offset++) {
      const idx = centerBin + offset;
      if (idx >= minBin && idx <= maxBin) harmonicBins[idx] = 1;
    }
  }

  let harmonicEnergy = 0;
  let totalEnergy = 0;
  for (let i = minBin; i <= maxBin; i++) {
    const db = fftDbData[i];
    if (!Number.isFinite(db) || db <= -110) continue;
    const power = Math.pow(10, db / 10);
    totalEnergy += power;
    if (harmonicBins[i]) harmonicEnergy += power;
  }
  if (totalEnergy <= 0) return 0;
  return Number(Math.max(0, Math.min(100, (harmonicEnergy / totalEnergy) * 100)).toFixed(1));
}

/**
 * Convert Hz to MIDI note number (A4 = 440 Hz = MIDI 69).
 */
export function freqToMidi(freq) {
  if (freq <= 0) return -1;
  return Math.round(12 * Math.log2(freq / 440) + 69);
}

export function midiToFreq(midi, refFreq = 440) {
  return refFreq * Math.pow(2, (midi - 69) / 12);
}

// Global synth context for reference tone oscillator
let globalSynthCtx = null;

/**
 * Play a synthetic reference tone using Web Audio Oscillator (sine or triangle).
 * Features smooth attack/decay envelope to prevent clipping clicks.
 */
export function playReferenceTone(freq, duration = 0.8, type = 'triangle') {
  if (typeof window === 'undefined') return null;
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (!AudioCtx) return null;
  if (!globalSynthCtx || globalSynthCtx.state === 'closed') {
    globalSynthCtx = new AudioCtx();
  }
  if (globalSynthCtx.state === 'suspended') {
    globalSynthCtx.resume().catch(() => {});
  }

  const osc = globalSynthCtx.createOscillator();
  const gain = globalSynthCtx.createGain();
  osc.type = (type === 'sine' || type === 'triangle') ? type : 'triangle';
  osc.frequency.setValueAtTime(freq, globalSynthCtx.currentTime);

  const now = globalSynthCtx.currentTime;
  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(0.25, now + 0.03);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);

  osc.connect(gain);
  gain.connect(globalSynthCtx.destination);

  osc.start(now);
  osc.stop(now + duration + 0.05);
  return osc;
}

/**
 * Convert Hz to note name + octave + cents deviation.
 * Supports intonation hysteresis damping (0.60 semitones) and ±10 cents stability damping.
 * Returns { note, octave, cents, midiNote, closestFreq, freq }
 */
export function freqToNote(freq, refFreq = 440, currentMidi = null) {
  if (freq <= 0) return null;
  const rawMidi = 12 * Math.log2(freq / refFreq) + 69;
  let midiRounded = Math.round(rawMidi);

  // Requirement 14: Intonation hysteresis damping near semitone boundary
  if (currentMidi !== null && currentMidi > 0) {
    const diff = rawMidi - currentMidi;
    if (Math.abs(diff) < 0.60) {
      midiRounded = currentMidi;
    }
  }

  let cents = Math.round((rawMidi - midiRounded) * 100);
  // Suppress jitter within ±10 cents of target note
  if (Math.abs(cents) <= 10) {
    cents = 0;
  }

  const octave = Math.floor(midiRounded / 12) - 1;
  const noteName = NOTE_NAMES[((midiRounded % 12) + 12) % 12];
  const closestFreq = refFreq * Math.pow(2, (midiRounded - 69) / 12);
  return { note: noteName, octave, cents, midiNote: midiRounded, closestFreq, freq };
}

/**
 * Standard Vocal Fach benchmarks for human vocal range classification.
 */
export const FACH_BENCHMARKS = [
  { name: 'Bass',         low: 40, high: 64, lowName: 'E2', highName: 'E4', desc: 'Suara pria rendah bervolume tebal' },
  { name: 'Bariton',      low: 43, high: 67, lowName: 'G2', highName: 'G4', desc: 'Suara pria medium hangat & fleksibel' },
  { name: 'Tenor',        low: 48, high: 72, lowName: 'C3', highName: 'C5', desc: 'Suara pria tinggi terang & bertenaga' },
  { name: 'Alto',         low: 53, high: 77, lowName: 'F3', highName: 'F5', desc: 'Suara wanita rendah bulat (contralto)' },
  { name: 'Mezzo-Sopran', low: 55, high: 79, lowName: 'G3', highName: 'G5', desc: 'Suara wanita medium dinamis' },
  { name: 'Sopran',       low: 60, high: 84, lowName: 'C4', highName: 'C6', desc: 'Suara wanita tinggi kristal & lincah' },
];

/**
 * Classify voice type based on lowest and highest MIDI notes.
 */
export function classifyVoiceType(lowMidi, highMidi) {
  let bestMatch = null;
  let bestScore = Infinity;
  for (const t of FACH_BENCHMARKS) {
    const score = Math.abs(lowMidi - t.low) + Math.abs(highMidi - t.high);
    if (score < bestScore) { bestScore = score; bestMatch = t; }
  }
  return bestMatch?.name ?? 'Tidak Diketahui';
}

/**
 * Compute resonance balance from FFT magnitude data.
 * Returns { chest, mask, head } as percentages 0-100.
 */
export function computeResonance(fftData, sampleRate, fftSize) {
  const binHz = sampleRate / fftSize;
  let chest = 0, mask = 0, head = 0, total = 0;

  for (let i = 0; i < fftData.length; i++) {
    const freq = i * binHz;
    const mag = Math.pow(10, fftData[i] / 20); // dB to linear
    total += mag;
    if (freq >= 100 && freq < 400)  chest += mag;
    if (freq >= 400 && freq < 2000) mask  += mag;
    if (freq >= 2000 && freq < 5000) head += mag;
  }

  if (total === 0) return { chest: 33, mask: 33, head: 33 };
  const scale = 100 / (chest + mask + head || 1);
  return {
    chest: Math.round(chest * scale),
    mask:  Math.round(mask  * scale),
    head:  Math.round(head  * scale),
  };
}

/**
 * Compute RMS volume in dB from a buffer.
 */
export function computeRMS(buffer) {
  let sum = 0;
  for (let i = 0; i < buffer.length; i++) sum += buffer[i] * buffer[i];
  const rms = Math.sqrt(sum / buffer.length);
  return rms > 0 ? 20 * Math.log10(rms) : -Infinity;
}

/**
 * Classify pitch deviation as flat/sharp/in-tune.
 */
export function classifyDeviation(cents) {
  if (cents < -20) return { label: 'Flat', cls: 'text-red' };
  if (cents > 20)  return { label: 'Sharp', cls: 'text-yellow' };
  return { label: 'In Tune ', cls: 'text-green' };
}

/**
 * Format MIDI note number to readable string like "C4", "A#3".
 */
export function midiToName(midi) {
  const oct = Math.floor(midi / 12) - 1;
  const name = NOTE_NAMES[((midi % 12) + 12) % 12];
  return `${name}${oct}`;
}

/**
 * Estimate vibrato from an array of recent pitch readings (Hz).
 * Returns { rate (Hz), depth (cents), hasVibrato }.
 */
export function estimateVibrato(pitchHistory) {
  if (pitchHistory.length < 20) return { rate: 0, depth: 0, hasVibrato: false };

  const validHz = pitchHistory.filter(h => h > 0);
  if (validHz.length < 16) return { rate: 0, depth: 0, hasVibrato: false };

  const mean = validHz.reduce((a, b) => a + b, 0) / validHz.length;
  const diffs = validHz.map(h => h - mean);

  // Zero crossings -> estimate rate
  let crossings = 0;
  for (let i = 1; i < diffs.length; i++) {
    if (diffs[i - 1] * diffs[i] < 0) crossings++;
  }
  const rate = (crossings / 2) / (validHz.length / 10);

  const maxHz = Math.max(...validHz);
  const minHz = Math.min(...validHz);
  const depth = Math.round(1200 * Math.log2(maxHz / minHz));

  const hasVibrato = rate >= 4 && rate <= 8 && depth >= 20 && depth <= 150;
  return { rate: +rate.toFixed(1), depth, hasVibrato };
}

/**
 * Calculate Jitter (relative period perturbation) from pitch series (Hz).
 * Clinical vocal standard: Jitter < 1.04% is normal vocal fold vibration.
 */
export function computeJitter(pitchHistory) {
  const valid = pitchHistory.filter(f => f > 60 && f < 1200);
  if (valid.length < 5) return 0;
  const periods = valid.map(f => 1 / f);
  let sumDiff = 0;
  for (let i = 1; i < periods.length; i++) {
    sumDiff += Math.abs(periods[i] - periods[i - 1]);
  }
  const meanPeriod = periods.reduce((a, b) => a + b, 0) / periods.length;
  if (meanPeriod === 0) return 0;
  const jitterLocal = (sumDiff / (periods.length - 1)) / meanPeriod;
  return +(jitterLocal * 100).toFixed(2);
}

/**
 * Calculate Shimmer (amplitude perturbation) and true Breath Support from RMS volume stream (dB).
 * Standard breath support reflects dynamic stability without abrupt pressure drop or choking.
 */
export function computeBreathSupport(rmsDbHistory) {
  const activeDb = rmsDbHistory.filter(db => Number.isFinite(db) && db > -45);
  if (activeDb.length < 5) return 75;
  const mean = activeDb.reduce((a, b) => a + b, 0) / activeDb.length;
  const variance = activeDb.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / activeDb.length;
  const stdDev = Math.sqrt(variance);

  // Semakin kecil standar deviasi dB saat menahan vokal, semakin prima dukungan napas
  // stdDev 1.0 - 2.5 dB = sangat stabil (skor 90-98%)
  // stdDev > 7.0 dB = napas goyah / bocor (skor < 65%)
  const score = Math.max(50, Math.min(98, Math.round(100 - stdDev * 6.5)));
  return score;
}

export default {
  detectPitch,
  detectPitchWithMetrics,
  computeHarmonicPurity,
  freqToMidi,
  midiToFreq,
  playReferenceTone,
  freqToNote,
  FACH_BENCHMARKS,
  classifyVoiceType,
  computeResonance,
  computeRMS,
  classifyDeviation,
  midiToName,
  estimateVibrato,
  computeJitter,
  computeBreathSupport,
  NOTE_NAMES
};