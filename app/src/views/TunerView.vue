<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { api, getStoredUser, clearAuth, isAdminUser } from '../api/client';
import { detectPitchWithMetrics, computeHarmonicPurity, freqToNote, playReferenceTone, midiToFreq, estimateVibrato } from '../utils/pitch';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import UserAvatar from '../components/UserAvatar.vue';

// -------------------------------------------------------------
// Auth & Navigation Drawer State
// -------------------------------------------------------------
const isNavOpen = ref(false);
const storedUser = ref(getStoredUser());
const isLoggedIn = computed(() => !!storedUser.value);
const isAdmin = computed(() => isAdminUser(storedUser.value));
watch(isNavOpen, (open) => {
  if (open) storedUser.value = getStoredUser();
});
const currentUserName = computed(() => storedUser.value?.name || 'Vokalis');
const currentUserTier = computed(() => {
  const tier = storedUser.value?.tier || 'Free';
  return tier.charAt(0).toUpperCase() + tier.slice(1);
});
const currentUserInitials = computed(() => {
  if (!storedUser.value?.name) return 'VS';
  const parts = storedUser.value.name.trim().split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }
  return storedUser.value.name.slice(0, 2).toUpperCase();
});
const currentUserAvatar = computed(() => storedUser.value?.avatar_url || null);

function syncAuth() {
  storedUser.value = getStoredUser();
}

async function handleLogout() {
  try {
    await api.logout();
  } catch {}
  clearAuth();
  storedUser.value = null;
  isNavOpen.value = false;
}

// -------------------------------------------------------------
// Audio & DSP Engine State (FigCraft Flow 04)
// -------------------------------------------------------------
const isRunning = ref(false);
const micError = ref(false);
const currentFreq = ref(0);
const noteData = ref(null);
const currentMidi = ref(null);
const rawCents = ref(0);
const currentDbFs = ref(-80);
const noiseThreshold = ref(-54); // dBFS threshold
const refFreq = ref(440); // 440 Hz default
const activeDrone = ref(null);
const vibratoRate = ref('—');
const pitchConfidencePct = ref(0);
const harmonicPurityPct = ref(0);
const pitchHistory = [];
const activeMicLabel = ref(getStoredUser()?.calibratedHardware || 'Mikrofon Sistem');

// Audio Context & Stream references
let audioCtx = null;
let micStream = null;
let analyser = null;
let animId = null;
let activeDroneStopFn = null;

// Presets (FigCraft Card_Presets)
const presets = [
  {
    hz: 440,
    title: 'A4 = 440 Hz (Standar Konservatori)',
    desc: 'Standar Musik Pop, Orkestra Modern, dan Teater',
  },
  {
    hz: 432,
    title: 'A4 = 432 Hz (Penyeteman Verdi)',
    desc: 'Penyeteman Alami Biometrik Klasik Italia',
  },
  {
    hz: 415,
    title: 'A4 = 415 Hz (Tuning Barok)',
    desc: 'Musik Era Klasik dan Repertoar Kuno',
  },
];

// Tone Drone Reference Bar (FigCraft Tone_Drone_Bar)
const referenceNotes = [
  { name: 'C3', midi: 48 },
  { name: 'G3', midi: 55 },
  { name: 'C4', midi: 60 },
  { name: 'E4', midi: 64 },
  { name: 'G4', midi: 67 },
  { name: 'A4', midi: 69 },
  { name: 'C5', midi: 72 },
];

// Computed State & Intonation Styling (FigCraft 5-state Law)
const isInTune = computed(() => {
  return currentFreq.value > 0 && Math.abs(rawCents.value) <= 10;
});

const isFlat = computed(() => {
  return currentFreq.value > 0 && rawCents.value < -10;
});

const isSharp = computed(() => {
  return currentFreq.value > 0 && rawCents.value > 10;
});

// Maps -50 cents to 0%, 0 cents to 50%, +50 cents to 100%
const meterPercentage = computed(() => {
  if (currentFreq.value === 0) return 50;
  const clamped = Math.max(-50, Math.min(50, rawCents.value));
  return ((clamped + 50) / 100) * 100;
});

const needleColor = computed(() => {
  if (currentFreq.value === 0) return '#A1A1AA';
  if (isInTune.value) return '#D5FF40';
  if (isFlat.value) return '#F59E0B';
  return '#EF4444';
});

const cardBorderClass = computed(() => {
  if (micError.value) return 'border-[#EF4444]/40';
  if (isInTune.value) return'border-[#D5FF40]/40';
  if (isFlat.value) return'border-amber-500/40';
  if (isSharp.value) return'border-red-500/40';
  if (currentFreq.value > 0) return 'border-white/[0.12]';
  return 'border-white/[0.08]';
});

const statusBadgeClass = computed(() => {
  if (micError.value) return 'bg-[#240A0A] border-[#EF4444]/40 text-[#EF4444]';
  if (!isRunning.value) return 'bg-[#141413] border-white/[0.08] text-[#A1A1AA]';
  if (currentFreq.value === 0) return 'bg-[#141413] border-[#3E520A] text-[#C4C7BA]';
  if (isInTune.value) return'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]';
  if (isFlat.value) return 'bg-amber-950/60 border-amber-800/40 text-amber-400';
  return 'bg-[#240A0A] border-[#4D1414] text-[#EF4444]';
});

const statusLabel = computed(() => {
  if (micError.value) return 'Mikrofon Terputus';
  if (!isRunning.value) return 'Standby';
  if (currentFreq.value === 0) return 'Mendengarkan...';
  if (isInTune.value) return 'In-Tune (±10 sen)';
  if (isFlat.value) return 'Terlalu Rendah (Flat)';
  return 'Terlalu Tinggi (Sharp)';
});

// Audio Loop & Pitch Detection
async function startTuner() {
  micError.value = false;

  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) {
      throw new Error('Web Audio API tidak didukung pada peramban ini.');
    }

    if (!audioCtx || audioCtx.state === 'closed') {
      audioCtx = new AudioCtx({ latencyHint: 'interactive' });
    }
    if (audioCtx.state === 'suspended') {
      await audioCtx.resume();
    }

    micStream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: false,
        noiseSuppression: false,
        autoGainControl: false,
      },
    });

    const activeTrack = micStream.getAudioTracks()[0];
    if (activeTrack && activeTrack.label) {
      activeMicLabel.value = activeTrack.label;
    }

    analyser = audioCtx.createAnalyser();
    analyser.fftSize = 2048;

    const source = audioCtx.createMediaStreamSource(micStream);
    source.connect(analyser);

    isRunning.value = true;
    processAudio();
  } catch (err) {
    console.error('Microphone initialization error:', err);
    micError.value = true;
    isRunning.value = false;
  }
}

function processAudio() {
  if (!isRunning.value || !analyser) return;

  const buffer = new Float32Array(analyser.fftSize);
  analyser.getFloatTimeDomainData(buffer);

  // 1. Calculate RMS Level in dBFS
  let sumSquares = 0;
  for (let i = 0; i < buffer.length; i++) {
    sumSquares += buffer[i] * buffer[i];
  }
  const rms = Math.sqrt(sumSquares / buffer.length);
  const db = rms > 0.00001 ? 20 * Math.log10(rms) : -80;
  currentDbFs.value = Math.max(-80, Math.min(0, Number(db.toFixed(1))));

  // 2. Noise Gate Filtering
  if (currentDbFs.value < noiseThreshold.value) {
    // Below threshold -> Treat as silence/ambient noise
    currentFreq.value = 0;
    noteData.value = null;
    rawCents.value = 0;
    pitchConfidencePct.value = 0;
    harmonicPurityPct.value = 0;
  } else {
    // 3. MPM / NSDF Pitch Detection with live clarity & FFT harmonic purity
    const { freq: detected, clarity } = detectPitchWithMetrics(buffer, audioCtx.sampleRate);
    if (detected > 40 && detected < 1200) {
      currentFreq.value = detected;
      pitchConfidencePct.value = Number((clarity * 100).toFixed(1));

      const freqBins = new Float32Array(analyser.frequencyBinCount);
      analyser.getFloatFrequencyData(freqBins);
      harmonicPurityPct.value = computeHarmonicPurity(freqBins, audioCtx.sampleRate, analyser.fftSize, detected);

      const res = freqToNote(detected, refFreq.value, currentMidi.value);
      if (res) {
        noteData.value = res;
        currentMidi.value = res.midiNote;
        rawCents.value = res.cents;
      }
      pitchHistory.push(detected);
      if (pitchHistory.length > 35) pitchHistory.shift();

      const vib = estimateVibrato(pitchHistory);
      if (vib.hasVibrato && vib.rate > 0) {
        vibratoRate.value = `${vib.rate.toFixed(1)} Hz (Alami)`;
      } else if (pitchHistory.length >= 15) {
        vibratoRate.value = 'Stabil (Lurus)';
      } else {
        vibratoRate.value = 'Mendeteksi...';
      }
    } else {
      currentFreq.value = 0;
      noteData.value = null;
      rawCents.value = 0;
      pitchConfidencePct.value = 0;
      harmonicPurityPct.value = 0;
      if (pitchHistory.length > 0) pitchHistory.length = 0;
      vibratoRate.value = '—';
    }
  }

  animId = requestAnimationFrame(processAudio);
}

function stopTuner() {
  isRunning.value = false;
  if (animId) cancelAnimationFrame(animId);
  if (micStream) {
    micStream.getTracks().forEach((track) => track.stop());
    micStream = null;
  }
  currentFreq.value = 0;
  noteData.value = null;
  rawCents.value = 0;
  pitchConfidencePct.value = 0;
  harmonicPurityPct.value = 0;
  pitchHistory.length = 0;
  vibratoRate.value = '—';
  currentMidi.value = null;
  currentDbFs.value = -80;
}

// Tone Generator Function
function triggerDrone(item) {
  if (activeDrone.value === item.name) {
    if (activeDroneStopFn) activeDroneStopFn();
    activeDrone.value = null;
    return;
  }

  if (activeDroneStopFn) activeDroneStopFn();

  const freq = midiToFreq(item.midi, refFreq.value);
  activeDrone.value = item.name;

  const osc = playReferenceTone(freq, 2.5, 'sine');
  if (osc) {
    activeDroneStopFn = () => {
      try { osc.stop(); } catch {}
    };
    setTimeout(() => {
      if (activeDrone.value === item.name) {
        activeDrone.value = null;
      }
    }, 2500);
  }
}

function selectPreset(p) {
  refFreq.value = p.hz;
  if (currentFreq.value > 0) {
    const res = freqToNote(currentFreq.value, refFreq.value, currentMidi.value);
    if (res) {
      noteData.value = res;
      rawCents.value = res.cents;
    }
  }
}

onMounted(() => {
  storedUser.value = getStoredUser();
  window.addEventListener('auth-change', syncAuth);
  window.addEventListener('storage', syncAuth);
});

onUnmounted(() => {
  window.removeEventListener('auth-change', syncAuth);
  window.removeEventListener('storage', syncAuth);
  stopTuner();
  if (audioCtx && audioCtx.state !== 'closed') {
    audioCtx.close();
  }
});
</script>

<template>
  <div class="min-h-screen lg:h-screen lg:max-h-screen bg-[#0F0F0F] text-white font-['Poppins'] flex flex-col p-2.5 sm:p-3 select-none overflow-y-auto lg:overflow-hidden antialiased">
    
    <!-- Main Full-bleed Layout Chassis (Fills 100% viewport, zero dead voids) -->
    <div class="w-full h-full flex flex-col justify-between flex-1 min-h-0 gap-2.5 overflow-visible lg:overflow-hidden">
      
      <!-- ======================================================== -->
      <!-- 1. TOP STUDIO UTILITY BAR (No Header Nav Links)          -->
      <!-- ======================================================== -->
      <header class="h-[42px] bg-[#141413] border border-[#282824] rounded-[8px] px-3.5 flex items-center justify-between shrink-0 shadow-sm">
        <!-- Top Left: Burger Button + Brand Title (Navigasi HANYA lewat burger) -->
        <div class="flex items-center gap-3">
          <button
            type="button"
            class="w-7 h-7 rounded-[6px] bg-[#0A0A09] border border-[#282824] hover:border-[#3E520A] hover:text-[#D5FF40] flex items-center justify-center text-[#C4C7BA] transition-colors cursor-pointer"
            @click="isNavOpen = !isNavOpen"
            title="Menu Navigasi"
          >
            <span class="material-symbols-rounded text-[18px]">menu</span>
          </button>

          <div class="w-[1px] h-3.5 bg-[#282824]"></div>

          <div class="flex items-center gap-2">
            <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40]"></span>
            <span class="font-bold text-xs text-white">VocalSense Studio</span>
            <span class="text-[#52525B] text-xs hidden sm:inline">/</span>
            <span class="text-[11px] text-[#A1A1AA] font-medium hidden sm:inline">Chromatic Tuner dan Noise Gate</span>
          </div>
        </div>

        <!-- Top Right: Live Telemetry Indicator & Profile / Login Action -->
        <div class="flex items-center gap-3">
          <!-- Live Status Indicator -->
          <div class="flex items-center gap-1.5 text-xs">
            <span
              class="w-1.5 h-1.5 rounded-full"
              :class="micError ?'bg-[#EF4444]': (isRunning ? (currentFreq > 0 ? (isInTune ?'bg-[#D5FF40]':'bg-amber-400') :'bg-[#10B981] animate-pulse') :'bg-[#A1A1AA]')"
            ></span>
            <span class="text-xs" :class="micError ? 'text-[#EF4444] font-semibold' : (isRunning ? (isInTune ? 'text-[#D5FF40] font-semibold' : 'text-white') : 'text-[#A1A1AA] font-medium')">
              {{ micError ? 'Mikrofon Error' : (isRunning ? (currentFreq > 0 ? `${noteData?.note || ''}${noteData?.octave || ''} (${rawCents > 0 ? '+' : ''}${rawCents} sen)` : 'Mendengarkan...') : 'DSP Siaga') }}
            </span>
          </div>

          <div class="w-[1px] h-3.5 bg-[#282824]"></div>

          <!-- User Profile / Login -->
          <router-link
            v-if="isLoggedIn"
            to="/profile"
            class="w-7 h-7 rounded-full bg-[#282824] border border-[#3F3F3E] hover:border-[#D5FF40] flex items-center justify-center text-[10px] font-semibold text-[#D5FF40] transition-colors cursor-pointer shadow-sm overflow-hidden"
            :title="`Profil: ${currentUserName} (${currentUserTier})`"
          >
            <UserAvatar :src="currentUserAvatar" :alt="currentUserName || 'Vokalis'" :initials="currentUserInitials" img-class="w-full h-full object-cover rounded-full" />
          </router-link>
          <router-link
            v-else
            to="/login"
            class="h-6 px-2.5 rounded-[4px] bg-[#1A2204] border border-[#3E520A] hover:border-[#D5FF40] flex items-center justify-center text-[10px] font-semibold text-[#D5FF40] transition-colors cursor-pointer"
            title="Masuk ke Akun VocalSense"
          >
            Masuk
          </router-link>
        </div>
      </header>

      <!-- ======================================================== -->
      <!-- 2. HEADER GROUP (FigCraft Header_Group)                  -->
      <!-- ======================================================== -->
      <div class="shrink-0 flex flex-col gap-0.5 px-1">
        <div class="flex items-center gap-2">
          <div
            class="inline-flex items-center gap-2 px-2 py-0.5 rounded-[4px] border text-[10.5px] font-semibold transition-colors"
            :class="statusBadgeClass"
          >
            <span
              class="w-1.5 h-1.5 rounded-[2px]"
              :class="isRunning && currentFreq > 0 ? (isInTune ?'bg-[#D5FF40]': (isFlat ?'bg-amber-400':'bg-[#EF4444]')) :'bg-[#A1A1AA]'"
            ></span>
            <span>{{ statusLabel }}</span>
          </div>

          <div class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-[4px] bg-[#141413] border border-white/[0.06] text-[10.5px] text-[#8E8E93]">
            <span class="w-1.5 h-1.5 rounded-full bg-[#10B981]"></span>
            <span>Sensor Nada (Toleransi <span class="font-mono tabular-nums">±10</span> sen)</span>
          </div>
        </div>

        <h1 class="text-xl sm:text-2xl font-semibold tracking-tight text-white mt-0.5">
          Chromatic Tuner dan Noise Gate
        </h1>
        <p class="text-[12px] text-[#8E8E93] leading-tight">
          Deteksi frekuensi intonasi presisi tinggi secara real-time langsung melalui mikrofon Anda.
        </p>
      </div>

      <!-- ======================================================== -->
      <!-- 3. GRID TUNER: FLEX-1 FILLS 100% OF REMAINING VIEWPORT   -->
      <!-- ======================================================== -->
      <div class="flex-1 min-h-0 w-full flex flex-col lg:flex-row gap-2.5 sm:gap-3.5 items-stretch overflow-hidden">
        
        <!-- LEFT: [8589943146] Card_Tuner_Dial (flex-1 h-full) -->
        <div
          class="flex-1 min-h-0 h-full rounded-[10px] sm:rounded-[12px] bg-[#191917] border p-4 sm:p-5 flex flex-col justify-between shadow-2xl relative transition-[width,left,transform,background-color,border-color] duration-200 overflow-hidden"
          :class="cardBorderClass"
        >
          <!-- Top Row: Calib & Mode -->
          <div class="flex items-center justify-between gap-3 border-b border-white/[0.06] pb-2.5 shrink-0">
            <div class="flex items-center gap-2 px-2.5 py-0.5 rounded-[20px] bg-[#141413] border border-white/[0.06] text-[11px]">
              <span class="text-[#A1A1AA] font-normal">Kalibrasi:</span>
              <span class="text-[#D5FF40] font-semibold">A4 = {{ refFreq }} Hz</span>
            </div>

            <div class="flex items-center gap-2 px-2.5 py-0.5 rounded-[20px] bg-[#141413] border border-white/[0.06] text-[11px]">
              <span class="text-[#8E8E93]">Mode:</span>
              <span class="text-white font-medium">Kromatik (Real-Time)</span>
            </div>
          </div>

          <!-- Center Pitch Display (Flexes Centrally in Available Height) -->
          <div class="flex-1 min-h-0 flex flex-col items-center justify-center text-center my-auto py-2">
            <!-- Large Note Typography (Poppins 84px) -->
            <div class="relative flex items-baseline justify-center select-none">
              <span
                class="text-6xl sm:text-7xl lg:text-8xl font-light tracking-tight transition-colors duration-150 font-sans"
                :class="micError ?'text-[#EF4444] font-bold': (currentFreq === 0 ?'text-[#A1A1AA]': (isInTune ?'text-[#D5FF40] font-bold': (isFlat ?'text-amber-400 font-medium':'text-[#EF4444] font-medium')))"
              >
                {{ micError ? 'Err' : (currentFreq > 0 && noteData ? noteData.note : '--') }}
              </span>
              <span
                v-if="!micError && currentFreq > 0 && noteData"
                class="text-2xl sm:text-3xl font-normal ml-1 transition-colors font-sans"
                :class="isInTune ? 'text-[#D5FF40]' : 'text-[#8E8E93]'"
              >
                {{ noteData.octave }}
              </span>
            </div>

            <!-- Frequency Readout -->
            <div class="text-[12px] sm:text-[13px] text-[#8E8E93] font-normal mt-2">
              <template v-if="micError">
                <span class="text-[#EF4444] font-semibold">Mikrofon Terputus atau Akses Ditolak</span>
              </template>
              <template v-else-if="currentFreq > 0 && noteData">
                <span class="text-white font-mono tabular-nums font-medium">{{ currentFreq.toFixed(1) }} Hz</span>
                <span class="text-[#E4E4E7] ml-2.5">Oktaf {{ noteData.octave }} ({{ isInTune ? 'Stabil' : (isFlat ? 'Terlalu Rendah' : 'Terlalu Tinggi') }})</span>
              </template>
              <template v-else-if="isRunning">
                <span class="text-[#D5FF40]">Mendengarkan nada vokal melalui mikrofon...</span>
              </template>
              <template v-else>
                <span>Menunggu nada, bunyikan vokal ke mikrofon</span>
              </template>
            </div>

            <!-- Cents Deviation Readout -->
            <div
              class="text-base sm:text-lg font-medium mt-1 tracking-tight transition-colors"
              :class="micError ? 'text-[#EF4444]' : (currentFreq === 0 ? 'text-[#A1A1AA]' : (isInTune ? 'text-[#D5FF40]' : (isFlat ? 'text-amber-400' : 'text-[#EF4444]')))"
            >
              <template v-if="micError">
                Periksa izin mikrofon pada peramban
              </template>
              <template v-else-if="currentFreq > 0">
                <span class="font-mono tabular-nums">{{ rawCents >= 0 ? `+${rawCents}` : `${rawCents}` }} sen</span>
                <span class="ml-2 text-sm font-normal">({{ isInTune ? 'Tepat' : (isFlat ? 'Flat' : 'Sharp') }})</span>
              </template>
              <template v-else>
                <span class="font-mono tabular-nums">0.0 sen</span>
              </template>
            </div>
          </div>

          <!-- Gauge Meter Track (Fixed Height Component in Space-Between Flow) -->
          <div class="flex flex-col gap-1.5 w-full max-w-[760px] mx-auto my-2 shrink-0">
            <div class="flex items-center justify-between text-[10px] text-[#A1A1AA] px-1">
              <span class="font-mono tabular-nums">-50 sen</span>
              <span class="font-mono tabular-nums">-25 sen</span>
              <span class="text-[#D5FF40] font-medium"><span class="font-mono tabular-nums">0</span> sen (In-Tune)</span>
              <span class="font-mono tabular-nums">+25 sen</span>
              <span class="font-mono tabular-nums">+50 sen</span>
            </div>

            <!-- Track Meter (h-[36px]) -->
            <div class="relative h-[36px] w-full rounded-[6px] bg-[#131313] border border-white/[0.06] overflow-hidden flex items-center">
              <div class="absolute left-[40%] w-[20%] h-full bg-[#D5FF40]/[0.08] border-x border-[#D5FF40]/30 flex items-center justify-center pointer-events-none"></div>
              <div class="absolute left-1/2 -translate-x-1/2 w-1 h-[28px] rounded-[2px] bg-[#3F3F46] pointer-events-none z-10"></div>
              <div class="absolute left-[25%] w-[1px] h-3 bg-white/10 pointer-events-none"></div>
              <div class="absolute left-[75%] w-[1px] h-3 bg-white/10 pointer-events-none"></div>

              <div
                class="absolute top-1 bottom-1 w-1.5 rounded-[2px] transition-[width,left,transform,background-color,border-color] duration-100 ease-out z-20 shadow-md -ml-[3px]"
                :style="{
                  left: `${meterPercentage}%`,
                  backgroundColor: needleColor,
                  boxShadow: isInTune ? '0 0 14px rgba(213,255,64,0.8)' : 'none'
                }"
              ></div>
            </div>
          </div>

          <!-- Dial Footer: Tone Drone Bar / Metrics Strip (shrink-0) -->
          <div class="border-t border-white/[0.06] pt-2.5 mt-1 shrink-0 flex flex-col gap-2">
            <!-- Active Note Metrics -->
            <div v-if="currentFreq > 0 && isRunning" class="grid grid-cols-1 sm:grid-cols-3 gap-2 w-full">
              <div class="p-2 rounded-[6px] bg-[#141413] border border-white/[0.06] flex flex-col">
                <span class="text-[10px] text-[#A1A1AA] font-medium">Deteksi Frekuensi</span>
                <span class="text-[11px] font-semibold text-white">MPM NSDF (<span class="font-mono tabular-nums">{{ pitchConfidencePct.toFixed(1) }}%</span> kunci)</span>
              </div>
              <div class="p-2 rounded-[6px] bg-[#141413] border border-white/[0.06] flex flex-col">
                <span class="text-[10px] text-[#A1A1AA] font-medium">Kecepatan Vibrato</span>
                <span class="text-[11px] font-semibold text-[#D5FF40]">{{ vibratoRate }}</span>
              </div>
              <div class="p-2 rounded-[6px] bg-[#141413] border border-white/[0.06] flex flex-col">
                <span class="text-[10px] text-[#A1A1AA] font-medium">Kemurnian Nada</span>
                <span class="text-[11px] font-semibold text-white"><span class="font-mono tabular-nums">{{ harmonicPurityPct.toFixed(1) }}%</span> kemurnian harmonik</span>
              </div>
            </div>

            <!-- Standby: Reference Tones -->
            <div v-else class="flex items-center justify-between flex-wrap gap-2">
              <div class="flex items-center gap-1.5 overflow-x-auto pb-0.5">
                <span class="text-[10px] text-[#8E8E93] font-medium mr-1 shrink-0">Nada Acuan:</span>
                <button
                  v-for="item in referenceNotes"
                  :key="item.name"
                  type="button"
                  @click="triggerDrone(item)"
                  class="h-7 px-2.5 rounded-[4px] border text-[11px] font-medium transition-[background-color,border-color,color,transform] shrink-0 cursor-pointer active:scale-95"
                  :class="activeDrone === item.name ?'bg-[#D5FF40] text-[#0F0F0F] border-[#D5FF40] font-bold':'bg-[#141413] border-white/[0.08] text-[#C4C7BA] hover:text-white hover:border-white/20'"
                >
                  {{ item.name }}
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- RIGHT: [8589943183] Sidebar_Controls (width: 400px, h-full, flex flex-col justify-between) -->
        <div class="w-full lg:w-[380px] xl:w-[420px] shrink-0 h-full rounded-[10px] sm:rounded-[12px] bg-[#191917] border border-white/[0.08] p-4 sm:p-5 flex flex-col justify-between shadow-2xl overflow-y-auto">
          
          <!-- Normal Controls State -->
          <div v-if="!micError" class="flex flex-col gap-4">
            <!-- Card Noise Gate -->
            <div class="flex flex-col gap-2">
              <div class="flex items-center justify-between">
                <span class="text-xs font-semibold text-white">Noise Gate dan Ambang Batas Suara</span>
                <span
                  class="text-[10px] font-medium px-1.5 py-0.5 rounded-[3px] border"
                  :class="currentDbFs >= noiseThreshold ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]' : 'bg-[#141413] border-white/[0.08] text-[#A1A1AA]'"
                >
                  {{ currentDbFs >= noiseThreshold ? 'Vokal Terbaca' : 'Senyap' }}
                </span>
              </div>
              <p class="text-[10.5px] leading-relaxed text-[#8E8E93]">
                Meredam desis ruangan dan dengung AC di bawah batas ambang saat hening.
              </p>

              <!-- Threshold Slider -->
              <div class="flex flex-col gap-1 pt-0.5">
                <div class="flex items-center justify-between text-[10px] text-[#8E8E93]">
                  <span>Sensitivitas Ambang:</span>
                  <span class="font-mono tabular-nums text-[#D5FF40]">{{ noiseThreshold }} dBFS</span>
                </div>
                <input
                  type="range"
                  min="-72"
                  max="-30"
                  step="1"
                  v-model.number="noiseThreshold"
                  class="w-full accent-[#D5FF40] cursor-pointer h-1.5 bg-[#131313] rounded-lg"
                />
              </div>

              <!-- Live VU Meter Input Level -->
              <div class="flex flex-col gap-1 pt-0.5">
                <div class="flex items-center justify-between text-[10px] text-[#A1A1AA]">
                  <span>Level Masukan:</span>
                  <span class="font-mono tabular-nums" :class="currentDbFs >= noiseThreshold ? 'text-white' : 'text-[#A1A1AA]'">{{ currentDbFs }} dBFS</span>
                </div>
                <div class="h-1.5 w-full rounded-full bg-[#131313] border border-white/[0.06] overflow-hidden relative">
                  <div
                    class="h-full transition-[width,left,transform,background-color,border-color] duration-75"
                    :style="{
                      width: `${Math.min(100, Math.max(0, ((currentDbFs + 80) / 80) * 100))}%`,
                      backgroundColor: currentDbFs >= noiseThreshold ? '#D5FF40' : '#A1A1AA'
                    }"
                  ></div>
                </div>
              </div>
            </div>

            <!-- Divider -->
            <div class="h-[1px] w-full bg-white/[0.06]"></div>

            <!-- Card Presets: Standar Penalaan -->
            <div class="flex flex-col gap-2">
              <span class="text-xs font-semibold text-white">Standar Penalaan</span>
              <div class="flex flex-col gap-1.5">
                <div
                  v-for="p in presets"
                  :key="p.hz"
                  @click="selectPreset(p)"
                  class="p-2.5 rounded-[6px] border transition-colors cursor-pointer flex flex-col gap-0.5 select-none"
                  :class="refFreq === p.hz ? 'bg-[#1E2614] border-[#D5FF40] text-[#D5FF40]' : 'bg-[#141413] border-white/[0.06] text-white hover:border-white/20'"
                >
                  <div class="flex items-center justify-between">
                    <span class="text-[11px] font-semibold" :class="refFreq === p.hz ? 'text-[#D5FF40]' : 'text-white'">
                      {{ p.title }}
                    </span>
                  </div>
                  <span class="text-[10px] leading-tight text-[#8E8E93]">
                    {{ p.desc }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- Troubleshooting State if Mic Error -->
          <div v-else class="flex flex-col gap-3 text-left">
            <div class="flex items-center gap-2 text-[#EF4444]">
              <span class="material-symbols-rounded text-[#EF4444] text-[20px]">error</span>
              <h2 class="text-xs font-semibold text-white">Pemecahan Masalah Mikrofon</h2>
            </div>

            <div class="flex flex-col gap-2 text-[11px] text-[#C4C7BA]">
              <div class="p-2 rounded-[6px] bg-[#141413] border border-white/[0.06]">
                <strong class="text-white block mb-0.5">1. Periksa Izin URL</strong>
                <span class="text-[#8E8E93]">Klik ikon gembok di bilah URL browser Anda.</span>
              </div>
              <div class="p-2 rounded-[6px] bg-[#141413] border border-white/[0.06]">
                <strong class="text-white block mb-0.5">2. Aktifkan Mikrofon</strong>
                <span class="text-[#8E8E93]">Ubah izin mikrofon menjadi Izinkan.</span>
              </div>
              <div class="p-2 rounded-[6px] bg-[#141413] border border-white/[0.06]">
                <strong class="text-white block mb-0.5">3. Sambungkan Ulang</strong>
                <span class="text-[#8E8E93]">Tekan tombol coba lagi di bawah ini.</span>
              </div>
            </div>
          </div>

          <!-- Bottom Button: Pinned at the Base of the Sidebar -->
          <div class="pt-3 mt-auto border-t border-white/[0.06] shrink-0">
            <button
              v-if="!isRunning"
              type="button"
              @click="startTuner"
              class="h-9 w-full rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] font-semibold text-xs flex items-center justify-center gap-2 transition-[background-color,border-color,color,transform] cursor-pointer active:scale-95"
            >
              <span class="material-symbols-rounded text-[18px]">mic</span>
              <span>Mulai Deteksi Mikrofon</span>
            </button>
            <button
              v-else
              type="button"
              @click="stopTuner"
              class="h-9 w-full rounded-[6px] bg-[#141413] hover:bg-[#221212] border border-[#EF4444]/40 text-[#EF4444] font-semibold text-xs flex items-center justify-center gap-2 transition-[background-color,border-color,color,transform] cursor-pointer active:scale-95"
            >
              <span class="w-1.5 h-1.5 rounded-full bg-[#EF4444] animate-pulse"></span>
              <span>Hentikan Deteksi</span>
            </button>
          </div>

        </div>

      </div>

    </div>

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Chromatic Tuner dan Pitch Pipe"
      :page-subtitle="`Kalibrasi Konser A4 = ${refFreq} Hz`"
      :status-badge="isRunning ? 'Mikrofon Live' : 'Siaga'"
      @close="isNavOpen = false"
    />

  </div>
</template>
