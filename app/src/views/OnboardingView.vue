<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import Navbar from '../components/Navbar.vue';
import { api, getStoredUser, setStoredUser } from '../api/client';
import { detectPitch, freqToNote } from '../utils/pitch';

const router = useRouter();
const route = useRoute();

// User info
const storedUser = ref(getStoredUser());
const userName = computed(() => storedUser.value?.name || 'Vokalis');

// Flow step: 1 (Mic), 2 (Fach), 3 (Goals)
const currentStep = ref(Number(route.query.step) || 1);

// ============================================================================
// STEP 1: Real-Time Hardware & Ingestion
// ============================================================================
const audioDevices = ref([]);
const selectedDeviceId = ref('');
const selectedDeviceLabel = ref('Mendeteksi mikrofon sistem...');
const audioHardwareDetails = ref('WebAudio DSP Core');
const micConnected = ref(false);
const micPermissionGranted = ref(false);
const micError = ref(null);

// Live VU & Audio analysis
const vuLevel = ref(-60.0); // dBFS
const vuPercent = ref(0); // 0-100%
const measuredNoiseFloor = ref(-52.0); // dBFS
const bufferLatencyMs = ref(11.6);
const bufferSizeSamples = ref(1024);
const sampleRateKhz = ref(48);

// Calibration / 3s sensitivity test
const isCalibratingMic = ref(false);
const calibCountdown = ref(3);
const calibResult = ref(null);
let calibTimer = null;
let calibSamples = [];

// Audio Context & Stream objects
let audioCtx = null;
let micStream = null;
let analyser = null;
let animFrameId = null;
let rollingMinNoise = -50.0;
let noiseSampleCount = 0;

// Device enumeration & initialization
async function initAudioEngine(preferredDeviceId = null) {
  try {
    micError.value = null;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) {
      micError.value = 'Web Audio API tidak didukung pada peramban ini.';
      return;
    }

    if (!audioCtx || audioCtx.state === 'closed') {
      audioCtx = new AudioCtx({ latencyHint: 'interactive' });
    }
    if (audioCtx.state === 'suspended') {
      await audioCtx.resume();
    }

    // Stop existing stream tracks if switching devices
    if (micStream) {
      micStream.getTracks().forEach((t) => t.stop());
    }

    const constraints = {
      audio: preferredDeviceId ? { deviceId: { exact: preferredDeviceId } } : true,
    };

    micStream = await navigator.mediaDevices.getUserMedia(constraints);
    micPermissionGranted.value = true;
    micConnected.value = true;

    // Enumerate actual connected devices
    await refreshDeviceList();

    // Query active audio track properties
    const activeTrack = micStream.getAudioTracks()[0];
    const settings = activeTrack ? activeTrack.getSettings() : {};
    sampleRateKhz.value = Math.round((settings.sampleRate || audioCtx.sampleRate || 48000) / 1000);
    const channels = settings.channelCount || 1;
    audioHardwareDetails.value = `Driver WebAudio DSP (${sampleRateKhz.value} kHz, ${channels > 1 ? 'Stereo' : '1 Kanal Mono'})`;

    if (activeTrack && activeTrack.label) {
      selectedDeviceLabel.value = activeTrack.label;
      if (!selectedDeviceId.value && settings.deviceId) {
        selectedDeviceId.value = settings.deviceId;
      }
    }

    // Create and configure AnalyserNode
    analyser = audioCtx.createAnalyser();
    analyser.fftSize = 1024;
    analyser.smoothingTimeConstant = 0.25;

    bufferSizeSamples.value = analyser.fftSize;
    const baseLat = (audioCtx.baseLatency || 0.005) * 1000;
    const bufLat = (analyser.fftSize / (audioCtx.sampleRate || 48000)) * 1000;
    bufferLatencyMs.value = Number((baseLat + bufLat).toFixed(1));

    const source = audioCtx.createMediaStreamSource(micStream);
    source.connect(analyser);

    // Start continuous processing loop
    startProcessingLoop();
  } catch (err) {
    console.warn('Gagal mengakses mikrofon:', err);
    micError.value = err.message || 'Izin akses mikrofon diperlukan untuk kalibrasi audio real-time.';
    micConnected.value = false;
  }
}

async function refreshDeviceList() {
  try {
    const devices = await navigator.mediaDevices.enumerateDevices();
    const inputs = devices.filter((d) => d.kind === 'audioinput');
    audioDevices.value = inputs;
    if (inputs.length > 0 && !selectedDeviceId.value) {
      const active = inputs.find((d) => d.label === selectedDeviceLabel.value) || inputs[0];
      selectedDeviceId.value = active.deviceId;
      if (active.label) selectedDeviceLabel.value = active.label;
    }
  } catch (err) {
    console.warn('Enumerate devices failed:', err);
  }
}

async function onDeviceChange(event) {
  const deviceId = event.target.value;
  selectedDeviceId.value = deviceId;
  const dev = audioDevices.value.find((d) => d.deviceId === deviceId);
  if (dev) {
    selectedDeviceLabel.value = dev.label || 'Mikrofon Eksternal';
  }
  await initAudioEngine(deviceId);
}

function startProcessingLoop() {
  if (animFrameId) cancelAnimationFrame(animFrameId);

  const buffer = new Float32Array(analyser ? analyser.fftSize : 1024);

  const processFrame = () => {
    if (analyser && micConnected.value) {
      analyser.getFloatTimeDomainData(buffer);

      // RMS dBFS Calculation
      let sum = 0;
      for (let i = 0; i < buffer.length; i++) {
        sum += buffer[i] * buffer[i];
      }
      const rms = Math.sqrt(sum / buffer.length);
      const db = rms > 0.00001 ? 20 * Math.log10(rms) : -60.0;
      const clampedDb = Math.max(-60, Math.min(0, db));
      vuLevel.value = Number(clampedDb.toFixed(1));

      // VU Percent (map -60 dBFS to 0%, 0 dBFS to 100%)
      const pct = ((clampedDb + 60) / 60) * 100;
      vuPercent.value = Math.max(0, Math.min(100, Math.round(pct)));

      // Ambient noise floor tracker (rolling minimum during quiet frames)
      noiseSampleCount++;
      if (clampedDb < rollingMinNoise || noiseSampleCount % 90 === 0) {
        rollingMinNoise = Math.min(-36, Math.max(-65, clampedDb));
        measuredNoiseFloor.value = Number(rollingMinNoise.toFixed(1));
      }

      // If calibrating, accumulate sample
      if (isCalibratingMic.value) {
        calibSamples.push(clampedDb);
      }

      // If on Step 2 and live pitch test is active:
      if (currentStep.value === 2 && isLivePitchRunning.value) {
        processLivePitch(buffer);
      }
    }

    animFrameId = requestAnimationFrame(processFrame);
  };

  animFrameId = requestAnimationFrame(processFrame);
}

// 3s Sensitivity Calibration Routine
function runMicSensitivityTest() {
  if (isCalibratingMic.value) return;
  if (!micConnected.value) {
    initAudioEngine();
    return;
  }
  isCalibratingMic.value = true;
  calibCountdown.value = 3;
  calibSamples = [];
  calibResult.value = null;

  calibTimer = setInterval(() => {
    calibCountdown.value -= 1;
    if (calibCountdown.value <= 0) {
      clearInterval(calibTimer);
      finishCalibTest();
    }
  }, 1000);
}

function finishCalibTest() {
  isCalibratingMic.value = false;
  if (calibSamples.length > 0) {
    const sum = calibSamples.reduce((a, b) => a + b, 0);
    const avg = sum / calibSamples.length;
    const peak = Math.max(...calibSamples);
    calibResult.value = {
      avgDb: Number(avg.toFixed(1)),
      peakDb: Number(peak.toFixed(1)),
      status: avg > -32 ? 'Sensitivitas Optimal' : 'Sinyal Agak Rendah (Disarankan Dekatkan Mic)'
    };
  }
}

// ============================================================================
// STEP 2: Fach & Tessitura State + Real Live Pitch Testing
// ============================================================================
const fachMethod = ref('manual'); // 'live' or 'manual'
const selectedFachIndex = ref(3); // Default Tenor (index 3)

// Live Pitch Test State
const isLivePitchRunning = ref(false);
const liveTestTimeLeft = ref(30);
const livePitchNote = ref('-');
const livePitchFreq = ref(0);
const livePitchCents = ref(0);
const testedLowestNote = ref('');
const testedLowestMidi = ref(999);
const testedLowestFreq = ref(0);
const testedHighestNote = ref('');
const testedHighestMidi = ref(0);
const testedHighestFreq = ref(0);
const detectedRangeSemitones = ref(0);
const liveTestFinished = ref(false);
const liveRecommendedFach = ref('');
let livePitchTimer = null;

function processLivePitch(buffer) {
  if (!audioCtx) return;
  const detected = detectPitch(buffer, audioCtx.sampleRate);
  if (detected > 55 && detected < 1200) {
    livePitchFreq.value = Number(detected.toFixed(1));
    const note = freqToNote(detected, 440);
    if (note) {
      livePitchNote.value = `${note.note}${note.octave}`;
      livePitchCents.value = note.cents;

      // Track lowest note
      if (note.midiNote < testedLowestMidi.value) {
        testedLowestMidi.value = note.midiNote;
        testedLowestNote.value = `${note.note}${note.octave}`;
        testedLowestFreq.value = Number(detected.toFixed(1));
      }
      // Track highest note
      if (note.midiNote > testedHighestMidi.value) {
        testedHighestMidi.value = note.midiNote;
        testedHighestNote.value = `${note.note}${note.octave}`;
        testedHighestFreq.value = Number(detected.toFixed(1));
      }

      if (testedLowestMidi.value < 999 && testedHighestMidi.value > 0) {
        detectedRangeSemitones.value = Math.max(0, testedHighestMidi.value - testedLowestMidi.value);
        recommendFachFromRange(testedLowestMidi.value, testedHighestMidi.value);
      }
    }
  } else {
    livePitchNote.value = '-';
  }
}

function recommendFachFromRange(lowestMidi, highestMidi) {
  let idx = 3; // Tenor default
  if (lowestMidi >= 58) {
    idx = 0; // Sopran
  } else if (lowestMidi >= 54) {
    idx = 1; // Mezzo-Sopran
  } else if (lowestMidi >= 50 && highestMidi <= 77) {
    idx = 2; // Contralto
  } else if (lowestMidi >= 46) {
    idx = 3; // Tenor
  } else if (lowestMidi >= 43) {
    idx = 4; // Bariton
  } else {
    idx = 5; // Bass
  }
  selectedFachIndex.value = idx;
  liveRecommendedFach.value = fachCards[idx].name;
}

function startLivePitchTest() {
  if (isLivePitchRunning.value) return;
  if (!micConnected.value) {
    initAudioEngine();
  }
  isLivePitchRunning.value = true;
  liveTestFinished.value = false;
  liveTestTimeLeft.value = 30;
  testedLowestMidi.value = 999;
  testedHighestMidi.value = 0;
  testedLowestNote.value = '';
  testedHighestNote.value = '';
  detectedRangeSemitones.value = 0;

  livePitchTimer = setInterval(() => {
    liveTestTimeLeft.value -= 1;
    if (liveTestTimeLeft.value <= 0) {
      stopLivePitchTest();
    }
  }, 1000);
}

function stopLivePitchTest() {
  isLivePitchRunning.value = false;
  if (livePitchTimer) clearInterval(livePitchTimer);
  liveTestFinished.value = true;
}

const fachCards = [
  {
    name: 'Sopran',
    span: 'Rentang C4 - C6 (262 - 1047 Hz)',
    passaggio: 'Primo Eb5, Secondo F#5',
    repertoire: 'Coloratura / Lirico / Soubrette',
    primoNote: 'Eb5 / 622 Hz',
    secondoNote: 'F#5 / 740 Hz',
    tessitura: 'G4 - C6 (392 - 1047 Hz)',
    tolerance: '±10 cents',
    drill: 'Solfeggio Bellini Soprano C4-C6',
  },
  {
    name: 'Mezzo-Sopran',
    span: 'Rentang A3 - A5 (220 - 880 Hz)',
    passaggio: 'Primo E4, Secondo F5',
    repertoire: 'Drammatico / Rossini / Bel Canto',
    primoNote: 'E4 / 330 Hz',
    secondoNote: 'F5 / 698 Hz',
    tessitura: 'C4 - A5 (262 - 880 Hz)',
    tolerance: '±12 cents',
    drill: 'Solfeggio Cantabile A3-E5',
  },
  {
    name: 'Contralto',
    span: 'Rentang F3 - F5 (175 - 699 Hz)',
    passaggio: 'Primo D4, Secondo D5',
    repertoire: 'Deep Alto / Baroque Cantatas',
    primoNote: 'D4 / 294 Hz',
    secondoNote: 'D5 / 587 Hz',
    tessitura: 'A3 - F5 (220 - 699 Hz)',
    tolerance: '±15 cents',
    drill: 'Solfeggio Gravitas F3-D5',
  },
  {
    name: 'Tenor (Lyric / Spinto)',
    span: 'Rentang C3 - C5 (131 - 523 Hz)',
    passaggio: 'Primo E4, Secondo A4',
    repertoire: 'Puccini / Verdi / Bel Canto Tenore',
    primoNote: 'E4 / 330 Hz',
    secondoNote: 'A4 / 440 Hz',
    tessitura: 'C3 - C5 (131 - 523 Hz)',
    tolerance: '±15 cents untuk repertoar tenor',
    drill: 'Solfeggio Arpeggio C3-G4',
  },
  {
    name: 'Bariton',
    span: 'Rentang A2 - F4 (110 - 349 Hz)',
    passaggio: 'Primo B3, Secondo E4',
    repertoire: 'Kavalierbariton / Lieder / Operatik',
    primoNote: 'B3 / 247 Hz',
    secondoNote: 'E4 / 330 Hz',
    tessitura: 'C3 - E4 (131 - 330 Hz)',
    tolerance: '±12 cents',
    drill: 'Solfeggio Mozart Baritono A2-D4',
  },
  {
    name: 'Bass',
    span: 'Rentang E2 - E4 (82 - 330 Hz)',
    passaggio: 'Primo A3, Secondo D4',
    repertoire: 'Basso Cantante / Basso Profondo',
    primoNote: 'A3 / 220 Hz',
    secondoNote: 'D4 / 294 Hz',
    tessitura: 'G2 - C4 (98 - 262 Hz)',
    tolerance: '±15 cents',
    drill: 'Solfeggio Basso Profondo E2-C4',
  },
];

// ============================================================================
// STEP 3: Goals & Persistence
// ============================================================================
const selectedGenres = ref(['Pop dan R&B', 'Seriosa dan Klasik']);
const availableGenres = [
  'Pop dan R&B',
  'Seriosa dan Klasik',
  'Teater Musikal',
  'Jazz dan Soul',
  'Rock / Kontemporer'
];

const selectedCommitment = ref('20m'); // '10m', '20m', '45m'

const toggleGenre = (g) => {
  if (selectedGenres.value.includes(g)) {
    if (selectedGenres.value.length > 1) {
      selectedGenres.value = selectedGenres.value.filter((x) => x !== g);
    }
  } else {
    selectedGenres.value.push(g);
  }
};

const completeOnboarding = async () => {
  const selected = fachCards[selectedFachIndex.value];
  const user = getStoredUser();
  if (!user || !user.id) {
    router.push('/login');
    return;
  }
  user.voiceType = selected.name;
  user.vocalProfileCalibrated = true;
  user.dailyCommitment = selectedCommitment.value;
  user.genres = selectedGenres.value;
  user.calibratedHardware = selectedDeviceLabel.value;
  user.calibratedNoiseFloor = measuredNoiseFloor.value;
  user.calibratedLatency = bufferLatencyMs.value;
  setStoredUser(user);

  const nominalRangeMap = {
    0: { low: 'C4', high: 'C6' },
    1: { low: 'A3', high: 'A5' },
    2: { low: 'F3', high: 'F5' },
    3: { low: 'C3', high: 'C5' },
    4: { low: 'A2', high: 'F4' },
    5: { low: 'E2', high: 'E4' },
  };
  const nominal = nominalRangeMap[selectedFachIndex.value] || { low: 'C3', high: 'A4' };

  try {
    await api.updateProfile({
      voice_type: selected.name,
      lowest_note: testedLowestNote.value || nominal.low,
      highest_note: testedHighestNote.value || nominal.high,
      favorite_genre: Array.isArray(selectedGenres.value) ? selectedGenres.value.join(', ') : '',
    });
  } catch (err) {
    console.warn('Profile sync fallback:', err);
  }

  window.dispatchEvent(new Event('auth-change'));
  window.dispatchEvent(new Event('storage'));
  router.push('/studio');
};

onMounted(async () => {
  storedUser.value = getStoredUser();
  await initAudioEngine();
});

onUnmounted(() => {
  if (animFrameId) cancelAnimationFrame(animFrameId);
  if (calibTimer) clearInterval(calibTimer);
  if (livePitchTimer) clearInterval(livePitchTimer);
  if (micStream) micStream.getTracks().forEach((t) => t.stop());
  if (audioCtx && audioCtx.state !== 'closed') audioCtx.close();
});
</script>

<template>
  <div class="min-h-screen bg-[#0F0F0F] text-white font-['Poppins'] flex flex-col justify-between selection:bg-[#D5FF40] selection:text-[#0F0F0F] antialiased">
    <!-- Canonical Top Navbar -->
    <Navbar />

    <!-- Main Chassis Container (1080px Width Max matching FigCraft) -->
    <main class="flex-1 flex flex-col items-center justify-center px-4 py-8 sm:py-10">
      
      <!-- FigCraft Top Brand Subtitle (Visible in FigCraft Canvas) -->
      <div class="w-full max-w-[1080px] flex items-center gap-2 mb-4 px-1">
        <span class="w-1 h-[18px] rounded-[2px] bg-[#D5FF40]"></span>
        <span class="text-[14px] font-bold text-white">VocalSense AI</span>
        <span class="text-[#52525B] text-xs">/</span>
        <span class="text-[12px] text-[#C0C2B8] font-normal">Conservatory Workstation</span>
      </div>

      <!-- =================================================================================== -->
      <!-- STEP 1: SCREEN_ONBOARDING_01_MIC_HARDWARE [8589942144] (1080x860 Chassis) -->
      <!-- =================================================================================== -->
      <section
        v-if="currentStep === 1"
        class="w-full max-w-[1080px] rounded-[16px] bg-[#191917] border border-[#282824] p-8 sm:p-10 shadow-2xl flex flex-col gap-6"
      >
        <!-- Header Group -->
        <div>
          <h1 class="text-[20px] font-bold text-white leading-tight">Kalibrasi Mikrofon Real-Time</h1>
          <p class="text-[12px] text-[#C0C2B8] mt-1 leading-normal font-normal">
            Verifikasi input mikrofon, noise floor, dan latensi sebelum mulai merekam.
          </p>
        </div>

        <!-- Step Wizard Track [8589942151] (Height: 48px, fill:#131313, border:#282824) -->
        <div class="h-12 rounded-[8px] bg-[#131313] border border-[#282824] p-1.5 grid grid-cols-3 gap-2.5">
          <!-- Step 1 (Active) -->
          <div class="h-full rounded-[6px] bg-[#191917] border border-[#D5FF40] text-[#D5FF40] font-semibold text-[13px] flex items-center justify-center transition-[width,left,transform,background-color,border-color]">
            1. Mikrofon
          </div>
          <!-- Step 2 -->
          <div class="h-full rounded-[6px] bg-[#191917] border border-[#282824] text-[#94A3B8] font-normal text-[13px] flex items-center justify-center transition-[width,left,transform,background-color,border-color]">
            2. Karakter dan Wilayah Nada
          </div>
          <!-- Step 3 -->
          <div class="h-full rounded-[6px] bg-[#191917] border border-[#282824] text-[#94A3B8] font-normal text-[13px] flex items-center justify-center transition-[width,left,transform,background-color,border-color]">
            3. Target Latihan
          </div>
        </div>

        <!-- Card Device Selector [8589942158] (fill:#131313, border:#282824, r:10) -->
        <div class="p-5 rounded-[10px] bg-[#131313] border border-[#282824] flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <label class="text-[14px] font-semibold text-white flex items-center gap-2">
              <span>Perangkat Input Audio</span>
              <span v-if="audioDevices.length > 0" class="text-[11px] text-[#A1A1AA] font-normal">
                ({{ audioDevices.length }} perangkat terdeteksi)
              </span>
            </label>
            <span
              class="px-3 py-1 text-[11px] font-bold rounded-full transition-colors shrink-0"
              :class="micConnected ? 'bg-[#D5FF40] text-[#191917]' : 'bg-[#EF4444]/20 text-[#EF4444] border border-[#EF4444]/40'"
            >
              {{ micConnected ? 'Terhubung (Optimal)' : 'Menghubungkan...' }}
            </span>
          </div>

          <!-- Dynamic Audio Device Selector -->
          <div class="relative">
            <select
              v-if="audioDevices.length > 1"
              :value="selectedDeviceId"
              @change="onDeviceChange"
              class="w-full h-11 rounded-[8px] bg-[#191917] border border-[#282824] px-4 text-[13px] font-medium text-white focus:outline-none focus:border-[#D5FF40] transition-colors appearance-none cursor-pointer"
            >
              <option v-for="dev in audioDevices" :key="dev.deviceId" :value="dev.deviceId">
                {{ dev.label || `Mikrofon ${dev.deviceId.slice(0, 8)}` }}
              </option>
            </select>
            <div
              v-else
              class="h-11 rounded-[8px] bg-[#191917] border border-[#282824] px-4 flex items-center justify-between"
            >
              <span class="text-[13px] font-medium text-white truncate">
                {{ selectedDeviceLabel }}
              </span>
              <span class="text-[11px] text-[#94A3B8] shrink-0">
                Default
              </span>
            </div>
          </div>

          <div class="flex items-center justify-between text-[11px] text-[#94A3B8] px-1">
            <span>{{ audioHardwareDetails }}</span>
            <button
              type="button"
              @click="initAudioEngine(selectedDeviceId)"
              class="text-[#D5FF40] hover:underline cursor-pointer"
            >
              Segarkan Driver
            </button>
          </div>
        </div>

        <!-- Card VU Meter [8589942164] (fill:#131313, border:#282824, r:10) -->
        <div class="p-5 rounded-[10px] bg-[#131313] border border-[#282824] flex flex-col gap-3.5">
          <div class="flex items-start justify-between">
            <div>
              <h2 class="text-[14px] font-semibold text-white">Uji Sensitivitas Mikrofon Real-Time</h2>
              <p class="text-[12px] text-[#C0C2B8] mt-0.5 font-normal">
                Ucapkan nada 'Aaaa' untuk memverifikasi level gain masukan suara.
              </p>
            </div>
            <div class="flex items-center gap-2">
              <span class="w-2 h-2 rounded-full" :class="vuLevel > -45 ? 'bg-[#D5FF40] animate-pulse' : 'bg-[#A1A1AA]'"></span>
              <span class="text-[11px] font-medium" :class="vuLevel > -45 ? 'text-[#D5FF40]' : 'text-[#A1A1AA]'">
                {{ vuLevel > -45 ? 'Sinyal Aktif' : 'Senyap' }}
              </span>
            </div>
          </div>

          <!-- VU Meter Track -->
          <div class="space-y-2">
            <div class="h-8 rounded-[6px] bg-[#191917] border border-[#282824] p-0.5 relative overflow-hidden flex items-center">
              <div
                class="h-full rounded-[4px] bg-[#D5FF40] flex items-center pl-3 transition-[width,left,transform,background-color,border-color] duration-75"
                :style="{ width: `${vuPercent}%` }"
              >
                <span class="text-[11.5px] font-extrabold text-[#191917] whitespace-nowrap">
                  <span class="font-mono tabular-nums">{{ vuLevel }}</span> dBFS ({{ vuLevel >= -22 && vuLevel <= -10 ? 'Optimal' : (vuLevel > -10 ? 'Keras' : 'Sensitif') }})
                </span>
              </div>
            </div>

            <!-- VU Scale Legend [8589942170] -->
            <div class="flex justify-between text-[11px] text-[#A1A1AA] px-1">
              <span class="font-mono tabular-nums">-60 dBFS</span>
              <span class="font-mono tabular-nums">-36 dBFS</span>
              <span class="text-[#D5FF40] font-semibold"><span class="font-mono tabular-nums">-18</span> dBFS (Ideal)</span>
              <span class="font-mono tabular-nums">-6 dBFS</span>
              <span class="text-[#EF4444]"><span class="font-mono tabular-nums">0</span> dBFS (Clip)</span>
            </div>
          </div>

          <!-- Calibration Feedback & Button Group -->
          <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pt-1">
            <button
              type="button"
              @click="runMicSensitivityTest"
              :disabled="isCalibratingMic"
              class="h-9 px-5 rounded-[8px] bg-[#191917] hover:bg-[#222220] border border-[#282824] hover:border-[#D5FF40]/40 text-white font-medium text-[12px] flex items-center justify-center gap-2 cursor-pointer transition-[background-color,border-color,color,transform] active:scale-[0.99] disabled:opacity-50"
            >
              <!-- Filled Rounded Mic Icon -->
              <span class="material-symbols-rounded text-[16px]">mic</span>
              <span>{{ isCalibratingMic ? `Menganalisis... ${calibCountdown}s` : 'Uji Suara (3 Detik)' }}</span>
            </button>

            <!-- Calibration Result Status -->
            <div v-if="calibResult" class="text-[11px] text-[#D5FF40] flex items-center gap-1.5">
              <span class="material-symbols-rounded text-[#D5FF40] text-[16px]">check_circle</span>
              <span>Rata-rata <span class="font-mono tabular-nums">{{ calibResult.avgDb }}</span> dBFS, puncak <span class="font-mono tabular-nums">{{ calibResult.peakDb }}</span> dBFS ({{ calibResult.status }})</span>
            </div>
            <div v-else class="text-[11px] text-[#A1A1AA]">
              Sensitivitas live aktif merespons suara ruangan.
            </div>
          </div>
        </div>

        <!-- Card Noise and Latency [8589942173] (fill:#131313, border:#282824, r:10) -->
        <div class="p-5 rounded-[10px] bg-[#131313] border border-[#282824] grid grid-cols-1 md:grid-cols-2 gap-6">
          <div class="flex flex-col justify-between">
            <span class="text-[13px] font-semibold text-white">Pemeriksaan Noise Floor</span>
            <p class="text-[12px] text-[#94A3B8] mt-1 leading-relaxed">
              Noise floor terukur: <strong class="text-white font-mono tabular-nums">{{ measuredNoiseFloor }} dBFS</strong> ({{ measuredNoiseFloor < -42 ? 'Kamar Senyap' : 'Tingkat Derau Sedang' }}). Noise Gate adaptif aktif otomatis.
            </p>
          </div>
          <div class="flex flex-col justify-between">
            <div>
              <span class="text-[13px] font-semibold text-white">Latensi Audio Buffer</span>
              <p class="text-[12px] text-[#94A3B8] mt-1 leading-relaxed">
                Buffer <span class="font-mono tabular-nums">{{ bufferSizeSamples }}</span> samples dengan latensi terukur <span class="font-mono tabular-nums">{{ bufferLatencyMs }}</span> ms. Pelacakan nada real-time aktif.
              </p>
            </div>
            <span class="text-[12px] font-bold text-[#D5FF40] mt-2 block">
              Latensi Rendah (<span class="font-mono tabular-nums">{{ bufferLatencyMs }}</span> ms), siap real-time
            </span>
          </div>
        </div>

        <!-- Action Buttons [8589942180, 8589942182] (700px Submit + 280px Skip in Row) -->
        <div class="flex flex-col-reverse sm:flex-row items-center gap-4 pt-1">
          <!-- btn_skip_mic (280px) -->
          <button
            type="button"
            @click="currentStep = 2"
            class="w-full sm:w-[280px] h-11 rounded-[8px] bg-[#191917] hover:bg-[#222220] border border-[#282824] text-[#C0C2B8] hover:text-white font-medium text-[13px] flex items-center justify-center transition-colors cursor-pointer"
          >
            Lewati
          </button>
          <!-- btn_submit_mic (700px) -->
          <button
            type="button"
            @click="currentStep = 2"
            class="flex-1 w-full sm:max-w-[700px] h-11 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] font-bold text-[13px] flex items-center justify-center transition-[background-color,border-color,color,transform] cursor-pointer active:scale-[0.99]"
          >
            Lanjut ke Fach Vokal
          </button>
        </div>
      </section>

      <!-- =================================================================================== -->
      <!-- STEP 2: SCREEN_ONBOARDING_02_FACH_TESSITURA [70093] (1080x850 Chassis) -->
      <!-- =================================================================================== -->
      <section
        v-else-if="currentStep === 2"
        class="w-full max-w-[1080px] rounded-[16px] bg-[#191917] border border-[#282824] p-8 sm:p-10 shadow-2xl flex flex-col gap-6"
      >
        <!-- Header Group with Target Icon [70097] -->
        <div class="flex items-center gap-3">
          <!-- Filled Rounded Target/Bullseye Icon -->
          <div class="w-8 h-8 rounded-[8px] bg-[#131313] border border-[#282824] flex items-center justify-center shrink-0">
            <span class="material-symbols-rounded text-white text-[16px]">graphic_eq</span>
          </div>
          <div>
            <h1 class="text-[18px] font-bold text-[#F8FAFC] leading-tight">Kalibrasi Profil Akustik</h1>
            <p class="text-[12px] text-[#94A3B8] mt-0.5 font-normal">
              Atur batas tessitura, passaggio, dan perangkat audio sebelum mulai merekam.
            </p>
          </div>
        </div>

        <!-- Step Wizard Track (Step 1 Completed Checkmark) [70101] -->
        <div class="h-12 rounded-[8px] bg-[#131313] border border-[#282824] p-1.5 grid grid-cols-3 gap-2.5">
          <!-- Step 1 (Done with Check) -->
          <div class="h-full rounded-[6px] bg-[#191917] border border-[#282824] text-white font-normal text-[13px] flex items-center justify-center gap-2">
            <!-- Filled Rounded Check Icon in Lime -->
            <span class="material-symbols-rounded text-[#D5FF40] text-[16px]">check_circle</span>
            <span>1. Mikrofon</span>
          </div>
          <!-- Step 2 (Active) -->
          <div class="h-full rounded-[6px] bg-[#191917] border border-[#D5FF40] text-[#D5FF40] font-semibold text-[13px] flex items-center justify-center">
            2. Karakter dan Wilayah Nada
          </div>
          <!-- Step 3 -->
          <div class="h-full rounded-[6px] bg-[#191917] border border-[#282824] text-[#94A3B8] font-normal text-[13px] flex items-center justify-center">
            3. Target Latihan
          </div>
        </div>

        <!-- Method Selector [70111, 70116] -->
        <div class="flex flex-col gap-2">
          <span class="text-[11px] font-bold text-[#C0C2B8]">
            Pilih metode penentuan Fach vokal
          </span>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <!-- Opt_Live_Pitch_Test (490x60) -->
            <div
              @click="fachMethod = 'live'"
              class="h-[64px] rounded-[8px] p-3.5 flex items-center gap-3.5 transition-colors cursor-pointer border"
              :class="fachMethod === 'live' ? 'bg-[#191917] border-[#D5FF40]' : 'bg-[#191917] border-[#282824] hover:border-white/20'"
            >
              <div class="w-8 h-8 rounded-full bg-[#131313] border border-[#282824] flex items-center justify-center shrink-0">
                <!-- Filled Rounded Microphone Icon -->
                <span class="material-symbols-rounded text-[16px]">mic</span>
              </div>
              <div>
                <span class="text-[13px] font-medium text-[#F8FAFC] block">Uji Jangkauan Vokal Live (30 Detik)</span>
                <span class="text-[11px] text-[#94A3B8] block leading-tight">Lantunkan vokal dari nada terendah ke tertinggi dengan pelacakan frekuensi real-time.</span>
              </div>
            </div>

            <!-- Opt_Manual_Fach (490x60) -->
            <div
              @click="fachMethod = 'manual'"
              class="h-[64px] rounded-[8px] p-3.5 flex items-center gap-3.5 transition-colors cursor-pointer border"
              :class="fachMethod === 'manual' ? 'bg-[#191917] border-[#D5FF40]' : 'bg-[#191917] border-[#282824] hover:border-white/20'"
            >
              <div class="w-8 h-8 rounded-full bg-[#D5FF40] flex items-center justify-center shrink-0">
                <!-- Filled Rounded Check Icon in Dark -->
                <span class="material-symbols-rounded text-[#191917] text-[16px]">check_circle</span>
              </div>
              <div>
                <span class="text-[13px] font-medium text-[#F8FAFC] block">Pilih Manual dari 6 Fach Konservatori</span>
                <span class="text-[11px] text-[#94A3B8] block leading-tight">Pilih klasifikasi suara sesuai rekomendasi pengajar vokal.</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Live Pitch Test Interactive Panel (Active when 'live' is chosen) -->
        <div
          v-if="fachMethod === 'live'"
          class="p-5 rounded-[10px] bg-[#131313] border border-[#D5FF40]/40 flex flex-col gap-4"
        >
          <div class="flex items-center justify-between">
            <div>
              <span class="text-[14px] font-bold text-white flex items-center gap-2">
                <span>Pelacakan Frekuensi Vokal Real-Time</span>
                <span v-if="isLivePitchRunning" class="px-2 py-0.5 text-[10px] font-semibold rounded-[6px] bg-[#D5FF40] text-[#0E0E0D]">
                  Merekam ({{ liveTestTimeLeft }}s)
                </span>
              </span>
              <p class="text-[11px] text-[#94A3B8] mt-0.5">
                Lantunkan vokal lembut (Aaaa/Oooo) dari nada terendah Anda menuju nada tertinggi.
              </p>
            </div>
            <button
              type="button"
              @click="isLivePitchRunning ? stopLivePitchTest() : startLivePitchTest()"
              class="h-9 px-4 rounded-[8px] font-bold text-[12px] flex items-center gap-2 cursor-pointer transition-[background-color,border-color,color,transform] active:scale-[0.99]"
              :class="isLivePitchRunning ? 'bg-[#EF4444] text-white hover:bg-[#DC2626]' : 'bg-[#D5FF40] text-[#191917] hover:bg-[#c6f030]'"
            >
              <span class="material-symbols-rounded text-[16px]">mic</span>
              <span>{{ isLivePitchRunning ? 'Selesai Lebih Awal' : 'Mulai Tes Jangkauan (30s)' }}</span>
            </button>
          </div>

          <!-- Real-Time Pitch Detection HUD -->
          <div class="grid grid-cols-1 sm:grid-cols-4 gap-3 bg-[#191917] p-4 rounded-[8px] border border-[#282824]">
            <div class="flex flex-col">
              <span class="text-[10.5px] text-[#A1A1AA]">Nada Terdeteksi</span>
              <span class="text-[22px] font-black text-[#D5FF40] mt-0.5">
                {{ livePitchNote }}
              </span>
              <span class="text-[11px] text-[#94A3B8]" :class="livePitchFreq > 0 ? 'font-mono tabular-nums' : ''">
                {{ livePitchFreq > 0 ? `${livePitchFreq} Hz` : 'Menunggu vokal...' }}
              </span>
            </div>

            <div class="flex flex-col">
              <span class="text-[10.5px] text-[#A1A1AA]">Nada Terendah</span>
              <span class="text-[18px] font-bold text-white mt-0.5">
                {{ testedLowestNote || '-' }}
              </span>
              <span class="text-[11px] text-[#94A3B8] font-mono tabular-nums">
                {{ testedLowestFreq > 0 ? `${testedLowestFreq} Hz` : '-' }}
              </span>
            </div>

            <div class="flex flex-col">
              <span class="text-[10.5px] text-[#A1A1AA]">Nada Tertinggi</span>
              <span class="text-[18px] font-bold text-white mt-0.5">
                {{ testedHighestNote || '-' }}
              </span>
              <span class="text-[11px] text-[#94A3B8] font-mono tabular-nums">
                {{ testedHighestFreq > 0 ? `${testedHighestFreq} Hz` : '-' }}
              </span>
            </div>

            <div class="flex flex-col">
              <span class="text-[10.5px] text-[#A1A1AA]">Lebar Jangkauan</span>
              <span class="text-[18px] font-bold text-white mt-0.5">
                {{ detectedRangeSemitones > 0 ? `${detectedRangeSemitones} Semitone` : '-' }}
              </span>
              <span class="text-[11px] text-[#D5FF40]">
                {{ liveRecommendedFach ? `Cocok: ${liveRecommendedFach.split('(')[0].trim()}` : '-' }}
              </span>
            </div>
          </div>
        </div>

        <!-- 6 Fach Cards Grid (3 cols x 2 rows, 320x150 r:12) [70121 - 70171] -->
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div
            v-for="(fach, idx) in fachCards"
            :key="fach.name"
            @click="selectedFachIndex = idx"
            class="h-[156px] rounded-[12px] p-4 flex flex-col justify-between transition-colors cursor-pointer relative"
            :class="selectedFachIndex === idx
              ?'bg-[#131313] border-2 border-[#D5FF40]'
              : 'bg-[#191917] border border-[#282824] hover:border-white/20'"
          >
            <!-- Card Header -->
            <div class="flex items-start justify-between">
              <div>
                <span class="text-[14px] font-bold text-white block">{{ fach.name }}</span>
                <span class="text-[11px] text-[#94A3B8] block mt-0.5">{{ fach.span }}</span>
              </div>
              <!-- Selected Badge -->
              <span
                v-if="selectedFachIndex === idx"
                class="px-2.5 py-0.5 text-[10px] font-bold rounded-full bg-[#D5FF40] text-[#191917] shrink-0"
              >
                Terpilih
              </span>
            </div>

            <!-- Divider -->
            <div class="h-[1px] bg-[#2A2D3A]"></div>

            <!-- Passaggio & Repertoire -->
            <div class="space-y-0.5">
              <span class="text-[11px] font-medium text-[#F8FAFC] block">{{ fach.passaggio }}</span>
              <span class="text-[10.5px] text-[#94A3B8] block truncate">{{ fach.repertoire }}</span>
            </div>

            <!-- Action Button Inside Card -->
            <button
              type="button"
              class="w-full h-[28px] rounded-[6px] text-[11px] font-bold flex items-center justify-center gap-1.5 transition-colors"
              :class="selectedFachIndex === idx
                ? 'bg-[#D5FF40] text-[#191917]'
                : 'bg-[#131313] border border-[#282824] text-[#C0C2B8]'"
            >
              <span v-if="selectedFachIndex === idx" class="material-symbols-rounded text-[#191917] text-[16px]">check_circle</span>
              <span>{{ selectedFachIndex === idx ? 'Fach Terpilih' : 'Pilih Fach Ini' }}</span>
            </button>
          </div>
        </div>

        <!-- Acoustic Calib Detail Callout [70173] (1000x150, fill:#131313, border:#282824, r:10) -->
        <div class="p-4 sm:p-5 rounded-[10px] bg-[#131313] border border-[#282824] flex flex-col gap-2.5">
          <div class="flex items-center gap-2">
            <!-- Filled Rounded Info Icon -->
            <span class="material-symbols-rounded text-[#D5FF40] text-[16px] shrink-0">info</span>
            <span class="text-[13px] font-bold text-[#F8FAFC]">
              Kalibrasi Khusus {{ fachCards[selectedFachIndex].name }}
            </span>
          </div>

          <p class="text-[11px] text-[#94A3B8]">
            Profil {{ fachCards[selectedFachIndex].name }} mengaktifkan pemantauan register vokal:
          </p>

          <ul class="text-[11px] space-y-1.5 text-[#F8FAFC]">
            <li class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span><strong class="text-white">Primo Passaggio {{ fachCards[selectedFachIndex].primoNote }}:</strong> Deteksi transisi register chest ke mixed voice.</span></li>
            <li class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span><strong class="text-white">Secondo Passaggio {{ fachCards[selectedFachIndex].secondoNote }}:</strong> Pemantauan stabilitas laring di atas nada {{ fachCards[selectedFachIndex].secondoNote }}.</span></li>
            <li class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span><strong class="text-white">Toleransi Pitch:</strong> {{ fachCards[selectedFachIndex].tolerance }}.</span></li>
          </ul>

          <div class="h-[24px] px-3 rounded-[4px] bg-[#191917] border border-[#282824] text-[11px] text-[#F8FAFC] flex items-center w-fit mt-1">
            Rekomendasi Latihan: {{ fachCards[selectedFachIndex].drill }}
          </div>
        </div>

        <!-- Action Buttons (700px Submit + 280px Skip in Row) -->
        <div class="flex flex-col-reverse sm:flex-row items-center gap-4 pt-1">
          <!-- btn_m10_skip (280px) -->
          <button
            type="button"
            @click="currentStep = 3"
            class="w-full sm:w-[280px] h-11 rounded-[8px] bg-[#191917] hover:bg-[#222220] border border-[#282824] text-[#C0C2B8] hover:text-white font-medium text-[13px] flex items-center justify-center transition-colors cursor-pointer"
          >
            Lewati
          </button>
          <!-- btn_m10_submit (700px) -->
          <button
            type="button"
            @click="currentStep = 3"
            class="flex-1 w-full sm:max-w-[700px] h-11 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] font-bold text-[13px] flex items-center justify-center transition-[background-color,border-color,color,transform] cursor-pointer active:scale-[0.99]"
          >
            Simpan dan Lanjutkan
          </button>
        </div>
      </section>

      <!-- =================================================================================== -->
      <!-- STEP 3: SCREEN_ONBOARDING_03_GOALS_AND_SUCCESS [8589942184] (1080x680 Chassis) -->
      <!-- =================================================================================== -->
      <section
        v-else-if="currentStep === 3"
        class="w-full max-w-[1080px] rounded-[16px] bg-[#191917] border border-white/10 p-8 sm:p-10 shadow-2xl flex flex-col gap-6"
      >
        <!-- Header Group -->
        <div>
          <h1 class="text-[20px] font-bold text-white leading-tight">Target Latihan dan Kurikulum</h1>
          <p class="text-[12px] text-[#8E8E93] mt-1 leading-normal font-normal">
            Pilih genre vokal dan durasi latihan harian untuk menyusun katalog latihan.
          </p>
        </div>

        <!-- Step Wizard Track (Steps 1 & 2 Completed Checkmark) [8589942975] -->
        <div class="h-11 rounded-[8px] bg-[#131313] border border-[#282824] p-1 grid grid-cols-3 gap-2">
          <!-- Step 1 (Done) -->
          <div class="h-full rounded-[6px] bg-[#141413] border border-white/10 text-[#A0A09A] text-[12px] flex items-center justify-center gap-2">
            <span class="material-symbols-rounded text-[#D5FF40] text-[16px]">check_circle</span>
            <span>1. Mikrofon (Selesai)</span>
          </div>
          <!-- Step 2 (Done) -->
          <div class="h-full rounded-[6px] bg-[#141413] border border-white/10 text-[#A0A09A] text-[12px] flex items-center justify-center gap-2">
            <span class="material-symbols-rounded text-[#D5FF40] text-[16px]">check_circle</span>
            <span>2. Fach (Selesai)</span>
          </div>
          <!-- Step 3 (Active) -->
          <div class="h-full rounded-[6px] bg-[#1E2614] border border-[#D5FF40] text-[#D5FF40] font-semibold text-[12px] flex items-center justify-center">
            3. Target Latihan
          </div>
        </div>

        <!-- Fokus Genre [8589942984] -->
        <div class="flex flex-col gap-2.5">
          <div class="flex items-center gap-2">
            <span class="text-[13px] font-bold text-white">Fokus Genre</span>
            <span class="text-[11px] text-[#A1A1AA]">Pilih satu atau lebih</span>
          </div>
          <div class="flex flex-wrap gap-2.5">
            <button
              v-for="g in availableGenres"
              :key="g"
              type="button"
              @click="toggleGenre(g)"
              class="h-9 px-4 rounded-full text-[12px] font-medium transition-colors cursor-pointer"
              :class="selectedGenres.includes(g)
                ? 'bg-[#D5FF40] text-[#191917] font-bold shadow-sm'
                : 'bg-[#141413] border border-white/10 text-[#A0A09A] hover:text-white'"
            >
              {{ g }}
            </button>
          </div>
        </div>

        <!-- Komitmen Harian [8589942999] -->
        <div class="flex flex-col gap-2.5">
          <div class="flex items-center gap-2">
            <span class="text-[13px] font-bold text-white">Komitmen Harian</span>
            <span class="text-[11px] text-[#A1A1AA]">Target ritme latihan rutin</span>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
            <!-- 10m -->
            <div
              @click="selectedCommitment = '10m'"
              class="p-3.5 rounded-[8px] border transition-colors cursor-pointer flex flex-col gap-1"
              :class="selectedCommitment === '10m'
                ?'bg-[#192012] border-2 border-[#D5FF40]'
                : 'bg-[#141413] border border-white/10 hover:border-white/30'"
            >
              <span class="text-[13px] font-bold text-white block">10 Menit / Hari</span>
              <p class="text-[11px] text-[#A1A1AA]">Pemanasan vokal dasar dan evaluasi rekaman.</p>
            </div>

            <!-- 20m (Recommended) -->
            <div
              @click="selectedCommitment = '20m'"
              class="p-3.5 rounded-[8px] border transition-colors cursor-pointer flex flex-col gap-1"
              :class="selectedCommitment === '20m'
                ?'bg-[#192012] border-2 border-[#D5FF40]'
                : 'bg-[#141413] border border-white/10 hover:border-white/30'"
            >
              <div class="flex items-center justify-between">
                <span class="text-[13px] font-bold text-white">20 Menit / Hari</span>
                <span class="px-2 py-0.5 text-[10px] font-bold rounded-full bg-[#D5FF40] text-[#191917]">
                  Rekomendasi
                </span>
              </div>
              <p class="text-[11px] text-[#C0C2B8]">Latihan tangga nada Solfeggio dan evaluasi vokal harian.</p>
            </div>

            <!-- 45m -->
            <div
              @click="selectedCommitment = '45m'"
              class="p-3.5 rounded-[8px] border transition-colors cursor-pointer flex flex-col gap-1"
              :class="selectedCommitment === '45m'
                ?'bg-[#192012] border-2 border-[#D5FF40]'
                : 'bg-[#141413] border border-white/10 hover:border-white/30'"
            >
              <span class="text-[13px] font-bold text-white block">45 Menit / Hari</span>
              <p class="text-[11px] text-[#A1A1AA]">Kurikulum penuh dan latihan transisi suara.</p>
            </div>
          </div>
        </div>

        <!-- Panel Rangkuman Profil Terkalibrasi [8589943016] -->
        <div class="p-5 rounded-[12px] bg-[#141413] border border-white/15 flex flex-col gap-3">
          <div class="flex items-center justify-between pb-1">
            <div class="flex items-center gap-2">
              <span class="text-[13px] font-bold text-white">Profil Terkalibrasi</span>
              <span class="text-[13px] text-[#8E8E93]">({{ userName }})</span>
            </div>
            <span class="px-2.5 py-1 text-[11px] font-bold rounded-full bg-[#1E2614] text-[#D5FF40] border border-[#D5FF40] flex items-center gap-1.5">
              <span class="material-symbols-rounded text-[#D5FF40] text-[16px]">check_circle</span>
              <span>Terverifikasi</span>
            </span>
          </div>

          <div class="h-[1px] bg-white/10"></div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-5 text-left">
            <div>
              <span class="text-[10.5px] font-semibold text-[#A1A1AA] block">
                Klasifikasi Karakter Vokal
              </span>
              <span class="text-[14px] font-bold text-white mt-0.5 block">
                {{ fachCards[selectedFachIndex].name }}
              </span>
              <span class="text-[11px] text-[#8E8E93] block mt-0.5">
                {{ testedLowestNote && testedHighestNote ? `Teruji: ${testedLowestNote} - ${testedHighestNote}` : fachCards[selectedFachIndex].span }}
              </span>
            </div>

            <div>
              <span class="text-[10.5px] font-semibold text-[#A1A1AA] block">
                Perangkat Audio
              </span>
              <span class="text-[14px] font-bold text-white mt-0.5 block truncate" :title="selectedDeviceLabel">
                {{ selectedDeviceLabel }}
              </span>
              <span class="text-[11px] text-[#8E8E93] block mt-0.5">
                Noise floor <span class="font-mono tabular-nums">{{ measuredNoiseFloor }}</span> dBFS, latensi <span class="font-mono tabular-nums">{{ bufferLatencyMs }}</span> ms
              </span>
            </div>

            <div>
              <span class="text-[10.5px] font-semibold text-[#A1A1AA] block">
                Rencana Latihan Awal
              </span>
              <span class="text-[14px] font-bold text-white mt-0.5 block">
                {{ fachCards[selectedFachIndex].drill }}
              </span>
              <span class="text-[11px] text-[#8E8E93] block mt-0.5">
                Fokus transisi register Primo Passaggio {{ fachCards[selectedFachIndex].primoNote.split('/')[0].trim() }}
              </span>
            </div>
          </div>
        </div>

        <!-- Launch Studio Button [8589943038] (998x48, fill:#D5FF40, text:#191917) -->
        <button
          type="button"
          @click="completeOnboarding"
          class="w-full h-12 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] font-bold text-[14px] flex items-center justify-center transition-[background-color,border-color,color,transform] cursor-pointer active:scale-[0.99]"
        >
          Masuk ke Studio
        </button>
      </section>

    </main>

    <!-- Bottom Chassis Footer -->
    <footer class="h-10 border-t border-[#282824] px-6 sm:px-12 flex items-center justify-between text-[11px] text-[#A1A1AA] bg-[#141413]">
      <span>&copy; 2026 VocalSense AI, Konservatori Akustik</span>
      <span>Kalibrasi Wizard Terkalibrasi</span>
    </footer>

  </div>
</template>
