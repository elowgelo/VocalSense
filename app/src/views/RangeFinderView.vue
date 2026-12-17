<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { api, getStoredUser, setStoredUser, clearAuth, isAdminUser } from '../api/client';
import { freqToNote, detectPitch, playReferenceTone } from '../utils/pitch';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import UserAvatar from '../components/UserAvatar.vue';

const router = useRouter();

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
// Range Finder Workflow Engine (FigCraft 5 Stages)
// -------------------------------------------------------------
// Stages: 'intro' | 'step1' | 'step2' | 'result' | 'inconclusive'
const currentStage = ref('intro');
const isListening = ref(false);
const isSaving = ref(false);
const saveSuccess = ref(false);

const currentFreq = ref(0);
const currentNote = ref('');
const holdProgress = ref(0);

const lowestNote = ref('');
const lowestFreq = ref(0);
const highestNote = ref('');
const highestFreq = ref(0);
const activeMicLabel = ref(getStoredUser()?.calibratedHardware || 'Mikrofon Sistem');

let audioCtx = null;
let micStream = null;
let analyser = null;
let animId = null;
let stabilityCounter = 0;

const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];

// 49 Keys from C2 (Midi 36) to C6 (Midi 84)
const whiteKeys = computed(() => {
  const keys = [];
  for (let midi = 36; midi <= 84; midi++) {
    const noteName = NOTE_NAMES[midi % 12];
    const octave = Math.floor(midi / 12) - 1;
    if (!noteName.includes('#')) {
      const freq = 440 * Math.pow(2, (midi - 69) / 12);
      keys.push({
        name: `${noteName}${octave}`,
        midi,
        freq
      });
    }
  }
  return keys;
});

const blackKeys = computed(() => {
  const keys = [];
  const totalWhite = whiteKeys.value.length;
  let whiteIdx = 0;

  for (let midi = 36; midi <= 84; midi++) {
    const noteName = NOTE_NAMES[midi % 12];
    const octave = Math.floor(midi / 12) - 1;
    if (noteName.includes('#')) {
      const freq = 440 * Math.pow(2, (midi - 69) / 12);
      const leftPercent = ((whiteIdx - 0.35) / totalWhite) * 100;
      keys.push({
        name: `${noteName}${octave}`,
        midi,
        freq,
        leftPercent
      });
    } else {
      whiteIdx++;
    }
  }
  return keys;
});

function noteToMidi(name) {
  if (!name) return 0;
  const match = name.match(/^([A-G]#?)([0-9])$/);
  if (!match) return 0;
  const notePart = match[1];
  const octPart = parseInt(match[2], 10);
  const noteIdx = NOTE_NAMES.indexOf(notePart);
  return (octPart + 1) * 12 + noteIdx;
}

const semitonesSpan = computed(() => {
  if (!lowestNote.value || !highestNote.value) return 0;
  const l = noteToMidi(lowestNote.value);
  const h = noteToMidi(highestNote.value);
  return Math.max(0, h - l);
});

const octavesSpan = computed(() => {
  return (semitonesSpan.value / 12).toFixed(1);
});

const isHigherThanLowest = computed(() => {
  if (!lowestNote.value || !currentNote.value) return false;
  return noteToMidi(currentNote.value) > noteToMidi(lowestNote.value);
});

// Classical Fach Database & Conservatory Specs
const FACH_SPECS = {
  SOPRANO: {
    name: 'Soprano Coloratura / Lyric Soprano',
    desc: 'Karakter vokal cerah, transparan, dan sangat lincah pada oktaf 4 hingga 6. Piawai dalam melodi bertempo cepat dan registrasi kepala tinggi.',
    primo: 'F#4',
    secondo: 'F#5',
    drill: 'Solfeggio Vokalina F4–C6'
  },
  MEZZO: {
    name: 'Mezzo-Soprano Lyrique',
    desc: 'Warna nada hangat dengan bobot dramatis di oktaf tengah (A3–E5). Menghubungkan resonansi dada dan campuran kepala secara seimbang.',
    primo: 'E4',
    secondo: 'E5',
    drill: 'Arpeggio Menengah A3–E5'
  },
  TENOR: {
    name: 'Tenor Leggero / Lyric Tenor',
    desc: 'Karakter vokal cerah dan lincah pada oktaf 4. Cocok untuk opera liris, solfeggio bertempo cepat, dan vokal kontemporer.',
    primo: 'E4',
    secondo: 'A4',
    drill: 'Solfeggio Arpeggio C3–G4'
  },
  BARITONE: {
    name: 'Baritone Drammatico / Kavalierbariton',
    desc: 'Fondasi nada rendah yang pekat dengan jangkauan tengah yang bertenaga. Sangat stabil dalam register dada dan pernapasan diafragma dalam.',
    primo: 'C#4',
    secondo: 'F#4',
    drill: 'Staccato Dada A2–E4'
  },
  BASS: {
    name: 'Basso Cantante / Basso Profondo',
    desc: 'Resonansi sub-harmonik mendalam dengan warna nada gelap dan berbobot. Memberikan kestabilan fondasi harmonik vokal.',
    primo: 'B3',
    secondo: 'E4',
    drill: 'Sub-harmonics Sustained E2–C4'
  }
};

const currentFach = computed(() => {
  if (!lowestNote.value || !highestNote.value) return FACH_SPECS.TENOR;
  const l = noteToMidi(lowestNote.value);
  const h = noteToMidi(highestNote.value);

  if (l >= 57) return FACH_SPECS.SOPRANO;
  if (l >= 53) return FACH_SPECS.MEZZO;
  if (l >= 48 && h >= 68) return FACH_SPECS.TENOR;
  if (l >= 43) return FACH_SPECS.BARITONE;
  return FACH_SPECS.BASS;
});

// Stage Tagline & Status Bar
const stageTagline = computed(() => {
  if (currentStage.value === 'intro') return 'Panduan Interaktif 2 Langkah';
  if (currentStage.value === 'step1') return 'Langkah 1: Nada Terendah';
  if (currentStage.value === 'step2') return 'Langkah 2: Nada Tertinggi';
  if (currentStage.value === 'result') return 'Pengujian Selesai (Terverifikasi)';
  return 'Deteksi Kurang Stabil';
});

const stageDotBg = computed(() => {
  if (currentStage.value === 'inconclusive') return 'bg-[#EF4444]';
  return 'bg-[#D5FF40]';
});

const stageDotColor = computed(() => {
  if (currentStage.value === 'inconclusive') return 'text-[#EF4444]';
  return 'text-[#D5FF40]';
});

// Key Highlight Logics
function getWhiteKeyClass(key) {
  const kMidi = key.midi;
  const lMidi = lowestNote.value ? noteToMidi(lowestNote.value) : -1;
  const hMidi = highestNote.value ? noteToMidi(highestNote.value) : -1;
  const curMidi = currentNote.value ? noteToMidi(currentNote.value) : -1;

  if (currentStage.value === 'step1' && kMidi === curMidi) {
    return'bg-[#D5FF40] text-[#191917] font-bold border-b-4 border-[#3E520A]';
  }

  if (currentStage.value === 'step2') {
    if (kMidi === lMidi || kMidi === curMidi) {
      return'bg-[#D5FF40] text-[#191917] font-bold border-b-4 border-[#3E520A]';
    }
    if (lMidi !== -1 && curMidi !== -1 && kMidi > lMidi && kMidi < curMidi) {
      return 'bg-[#1E2A12] text-[#D5FF40]';
    }
  }

  if (currentStage.value === 'result') {
    if (kMidi === lMidi || kMidi === hMidi) {
      return'bg-[#D5FF40] text-[#191917] font-bold border-b-4 border-[#3E520A]';
    }
    if (kMidi > lMidi && kMidi < hMidi) {
      return 'bg-[#1E2A12] text-[#D5FF40]';
    }
  }

  return 'bg-[#222220] text-[#A0A09A] hover:bg-[#282824] border-r border-[#141413] last:border-r-0';
}

function getBlackKeyClass(key) {
  const kMidi = key.midi;
  const lMidi = lowestNote.value ? noteToMidi(lowestNote.value) : -1;
  const hMidi = highestNote.value ? noteToMidi(highestNote.value) : -1;
  const curMidi = currentNote.value ? noteToMidi(currentNote.value) : -1;

  if (currentStage.value === 'step1' && kMidi === curMidi) {
    return'bg-[#D5FF40] text-[#191917] border-[#3E520A]';
  }

  if (currentStage.value === 'step2') {
    if (kMidi === lMidi || kMidi === curMidi) {
      return'bg-[#D5FF40] text-[#191917] border-[#3E520A]';
    }
    if (lMidi !== -1 && curMidi !== -1 && kMidi > lMidi && kMidi < curMidi) {
      return 'bg-[#2B3B18] text-[#D5FF40] border-[#3E520A]';
    }
  }

  if (currentStage.value === 'result') {
    if (kMidi === lMidi || kMidi === hMidi) {
      return'bg-[#D5FF40] text-[#191917] border-[#3E520A]';
    }
    if (kMidi > lMidi && kMidi < hMidi) {
      return 'bg-[#2B3B18] text-[#D5FF40] border-[#3E520A]';
    }
  }

  return 'bg-[#0E0E0D] border border-[#282824] hover:bg-[#181816]';
}

// Audio Synthesis for Key Click
function triggerKey(noteName, freq) {
  playReferenceTone(freq, 0.8, 'triangle');
}

// Stage Navigation
function beginStep1() {
  currentStage.value = 'step1';
  lowestNote.value = '';
  lowestFreq.value = 0;
  highestNote.value = '';
  highestFreq.value = 0;
  saveSuccess.value = false;
  startMicrophoneDetection();
}

function lockLowestNote() {
  if (!currentNote.value) return;
  lowestNote.value = currentNote.value;
  lowestFreq.value = currentFreq.value;
  currentStage.value = 'step2';
  stabilityCounter = 0;
  holdProgress.value = 0;
}

function lockHighestNote() {
  if (!currentNote.value) return;
  highestNote.value = currentNote.value;
  highestFreq.value = currentFreq.value;
  stopMicrophoneDetection();

  if (semitonesSpan.value >= 8) {
    currentStage.value = 'result';
  } else {
    currentStage.value = 'inconclusive';
  }
}

function resetToBeginning() {
  stopMicrophoneDetection();
  currentStage.value = 'intro';
  lowestNote.value = '';
  lowestFreq.value = 0;
  highestNote.value = '';
  highestFreq.value = 0;
  currentNote.value = '';
  currentFreq.value = 0;
  saveSuccess.value = false;
}

function setManualFallbackFach() {
  lowestNote.value = 'C3';
  lowestFreq.value = 130.8;
  highestNote.value = 'A4';
  highestFreq.value = 440.0;
  currentStage.value = 'result';
}

// Microphone Pitch Capture Engine
async function startMicrophoneDetection() {
  stopMicrophoneDetection();
  try {
    micStream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
    });

    const activeTrack = micStream.getAudioTracks()[0];
    if (activeTrack && activeTrack.label) {
      activeMicLabel.value = activeTrack.label;
    }

    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const source = audioCtx.createMediaStreamSource(micStream);
    analyser = audioCtx.createAnalyser();
    analyser.fftSize = 2048;
    source.connect(analyser);

    isListening.value = true;
    runPitchAnalysis();
  } catch (err) {
    console.error('Mic access error in RangeFinder:', err);
    isListening.value = false;
  }
}

function stopMicrophoneDetection() {
  isListening.value = false;
  if (animId) {
    cancelAnimationFrame(animId);
    animId = null;
  }
  if (micStream) {
    micStream.getTracks().forEach(t => t.stop());
    micStream = null;
  }
  if (audioCtx && audioCtx.state !== 'closed') {
    audioCtx.close();
    audioCtx = null;
  }
  holdProgress.value = 0;
}

function runPitchAnalysis() {
  if (!isListening.value || !analyser || !audioCtx) return;

  const buffer = new Float32Array(analyser.fftSize);
  analyser.getFloatTimeDomainData(buffer);

  const freq = detectPitch(buffer, audioCtx.sampleRate);
  if (freq > 50 && freq < 1200) {
    currentFreq.value = freq;
    const info = freqToNote(freq);
    if (info && info.note) {
      const fullNoteName = `${info.note}${info.octave}`;
      if (currentNote.value === fullNoteName) {
        stabilityCounter = Math.min(100, stabilityCounter + 4);
      } else {
        currentNote.value = fullNoteName;
        stabilityCounter = 15;
      }
      holdProgress.value = stabilityCounter;
    }
  } else {
    stabilityCounter = Math.max(0, stabilityCounter - 2);
    holdProgress.value = stabilityCounter;
  }

  animId = requestAnimationFrame(runPitchAnalysis);
}

// Save Profile Integration with Backend
async function saveProfileData() {
  if (isSaving.value) return;
  isSaving.value = true;
  saveSuccess.value = false;

  try {
    const lowest = lowestNote.value;
    const highest = highestNote.value;
    const rangeStr = `${lowest} - ${highest}`;
    const voiceType = currentFach.value.name;

    await api.updateProfile({
      lowest_note: lowest,
      highest_note: highest,
      voice_type: voiceType,
      vocal_range: rangeStr,
      vocal_type: voiceType,
    });

    const stored = getStoredUser() || {};
    stored.lowest_note = lowest;
    stored.highest_note = highest;
    stored.voice_type = voiceType;
    stored.vocal_range = rangeStr;
    stored.vocal_type = voiceType;
    setStoredUser(stored);

    saveSuccess.value = true;
    setTimeout(() => {
      router.push('/studio');
    }, 650);
  } catch (err) {
    console.error('Failed to sync vocal range to profile:', err);
  } finally {
    isSaving.value = false;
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
  stopMicrophoneDetection();
});
</script>

<template>
  <div class="min-h-screen bg-[#0F0F0F] text-white font-['Poppins'] flex flex-col p-2.5 sm:p-4 select-none antialiased">
    
    <!-- Top Utility Bar (h-[42px], exact matching Studio, NO header nav links) -->
    <header class="h-[42px] bg-[#141413] border border-[#282824] rounded-[8px] px-3.5 flex items-center justify-between shrink-0 shadow-sm mb-4">
      <!-- Left: Burger Menu Button + Brand Title (Navigasi hanya lewat burger) -->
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
          <span class="text-[11px] text-[#A1A1AA] font-medium hidden sm:inline">Uji Jangkauan Vokal</span>
        </div>
      </div>

      <!-- Right: Telemetry & Profile Action -->
      <div class="flex items-center gap-3">
        <div class="flex items-center gap-1.5 text-xs">
          <span
            class="w-1.5 h-1.5 rounded-full"
            :class="isListening ?'bg-[#D5FF40] animate-pulse': (currentStage ==='result'?'bg-[#10B981]': (currentStage ==='inconclusive'?'bg-[#EF4444]':'bg-[#A1A1AA]'))"
          ></span>
          <span class="text-xs" :class="isListening ? 'text-[#D5FF40] font-semibold' : (currentStage === 'result' ? 'text-[#10B981] font-semibold' : 'text-[#A1A1AA] font-medium')">
            {{ isListening ? (currentNote ? `Terdeteksi: ${currentNote}` : 'Mendengarkan...') : (currentStage === 'result' ? `${currentFach.name}` : (currentStage === 'inconclusive' ? 'Evaluasi Ulang' : 'Siaga')) }}
          </span>
        </div>

        <div class="w-[1px] h-3.5 bg-[#282824]"></div>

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

    <!-- Main Range Finder Content Canvas: Natural vertical stacking (FigCraft Exact 1:1) -->
    <main class="w-full max-w-[1240px] mx-auto flex flex-col gap-6 px-2 sm:px-6 py-2 flex-1">
      
      <!-- Header Group: Tagline, Title, and Description -->
      <div class="flex flex-col gap-1 text-left shrink-0">
        <div class="inline-flex items-center gap-1.5 text-xs font-semibold" :class="stageDotColor">
          <span class="w-2 h-2 rounded-full" :class="stageDotBg"></span>
          <span>{{ stageTagline }}</span>
        </div>

        <h1 class="text-2xl sm:text-3xl font-bold tracking-tight text-white mt-0.5">
          <template v-if="currentStage === 'intro'">Pencari Jangkauan Vokal</template>
          <template v-else-if="currentStage === 'step1'">Uji Nada Terendah</template>
          <template v-else-if="currentStage === 'step2'">Uji Nada Tertinggi</template>
          <template v-else-if="currentStage === 'result'">Hasil Jangkauan Vokal</template>
          <template v-else-if="currentStage === 'inconclusive'">Rentang Nada Belum Terdeteksi</template>
        </h1>

        <p class="text-[13px] text-[#8E8E93] max-w-2xl leading-relaxed">
          <template v-if="currentStage === 'intro'">
            Ukur batas nada terendah dan tertinggi alami untuk mengidentifikasi Fach vokal.
          </template>
          <template v-else-if="currentStage === 'step1'">
            Bunyikan vokal 'Aaaa' atau 'Oooo' pada nada terendah Anda dan tahan selama 2 detik hingga stabil.
          </template>
          <template v-else-if="currentStage === 'step2'">
            Bernyanyilah menaik hingga nada tertinggi yang nyaman (Head Voice / Falsetto) dan tahan stabil.
          </template>
          <template v-else-if="currentStage === 'result'">
            Biometrik vokal Anda telah dipetakan ke sistem klasifikasi Fach Konservatori Musik Internasional.
          </template>
          <template v-else-if="currentStage === 'inconclusive'">
            Algoritma mendeteksi selisih nada terendah dan tertinggi terlalu sempit atau noise latar mengganggu sinyal vokal.
          </template>
        </p>
      </div>

      <!-- ======================================================== -->
      <!-- STAGE 1: INTRO (Screen_Tools_05_RangeFinder_Intro 1:1)   -->
      <!-- ======================================================== -->
      <div v-if="currentStage === 'intro'" class="flex flex-col gap-5">
        <!-- 2 Step Cards Row (Side-by-Side, Clean FigCraft Style) -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <!-- Step 1 Card -->
          <div class="rounded-[10px] bg-[#141413] border border-[#282824] p-5 flex flex-col gap-1.5">
            <h3 class="text-sm font-bold text-white">Langkah 1: Nada Terendah</h3>
            <p class="text-xs text-[#8E8E93] leading-relaxed">
              Bernyanyilah menuruni tangga nada hingga nada paling rendah yang masih terdengar bulat dan nyaman.
            </p>
          </div>

          <!-- Step 2 Card -->
          <div class="rounded-[10px] bg-[#141413] border border-[#282824] p-5 flex flex-col gap-1.5">
            <h3 class="text-sm font-bold text-[#A0A09A]">Langkah 2: Nada Tertinggi</h3>
            <p class="text-xs text-[#A1A1AA] leading-relaxed">
              Bernyanyilah menaik hingga nada puncak tertinggi tanpa memaksakan pita suara atau straining.
            </p>
          </div>
        </div>

        <!-- Piano Visualizer Section -->
        <div class="flex flex-col gap-2">
          <div class="text-xs text-[#8E8E93] font-medium">
            Peta Tessitura Papan Piano (C2 - C6, 49 Tuts): Tekan tuts untuk mendengar nada pemanasan
          </div>

          <!-- Piano Deck Chassis -->
          <div class="w-full bg-[#141413] border border-[#232320] rounded-[10px] p-2.5 overflow-x-auto select-none shadow-inner">
            <div class="relative flex h-[130px] min-w-[880px]">
              <!-- White Keys -->
              <div
                v-for="wk in whiteKeys"
                :key="wk.name"
                @mousedown="triggerKey(wk.name, wk.freq)"
                class="flex-1 flex flex-col justify-end items-center pb-2 cursor-pointer transition-colors relative"
                :class="getWhiteKeyClass(wk)"
              >
                <!-- Only display octave C notes (C2, C3, C4, C5, C6) to match FigCraft -->
                <span
                  v-if="wk.name.startsWith('C')"
                  class="font-bold text-[9px] sm:text-[10px] text-[#8E8E93]"
                >
                  {{ wk.name }}
                </span>
              </div>

              <!-- Black Keys -->
              <div
                v-for="bk in blackKeys"
                :key="bk.name"
                @mousedown.stop="triggerKey(bk.name, bk.freq)"
                class="absolute top-0 w-[18px] sm:w-5 h-[76px] rounded-b-[4px] z-20 cursor-pointer transition-colors"
                :style="{ left: `${bk.leftPercent}%` }"
                :class="getBlackKeyClass(bk)"
              ></div>
            </div>
          </div>
        </div>

        <!-- Centered Action Button (FigCraft: Centered CTA right below piano) -->
        <div class="flex justify-center items-center pt-2 pb-6">
          <button
            type="button"
            @click="beginStep1"
            class="h-11 px-8 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-xs font-bold flex items-center justify-center gap-2 transition-[background-color,border-color,color,transform] cursor-pointer active:scale-98"
          >
            <span>Mulai Pengujian</span>
          </button>
        </div>
      </div>

      <!-- ======================================================== -->
      <!-- STAGE 2: STEP 1 LOWEST (Screen_Tools_06 FigCraft 1:1)    -->
      <!-- ======================================================== -->
      <div v-if="currentStage === 'step1'" class="flex flex-col gap-5">
        <!-- Det_Bar_Step1: Active Detection Card -->
        <div class="rounded-[10px] bg-[#141413] border-[1.5px] border-[#D5FF40] p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div class="flex flex-col gap-1.5">
            <span class="text-[10.5px] font-medium text-[#8E8E93]">
              Nada terendah terdeteksi saat ini:
            </span>
            <div class="flex items-baseline gap-3">
              <span class="text-4xl sm:text-5xl font-bold text-[#D5FF40]">
                {{ currentNote || '—' }}
              </span>
              <span class="text-xs sm:text-sm text-[#8E8E93]">
                <template v-if="currentFreq > 0">
                  <span class="font-mono tabular-nums text-white">{{ currentFreq.toFixed(1) }} Hz</span> (Terkalibrasi)
                </template>
                <template v-else>Mendengarkan suara...</template>
              </span>
            </div>

            <!-- Stability hold indicator -->
            <div v-if="holdProgress > 0" class="w-48 mt-1">
              <div class="flex justify-between text-[10px] text-[#8E8E93] mb-1">
                <span>Kestabilan Nada</span>
                <span class="text-[#D5FF40] font-mono tabular-nums">{{ Math.round(holdProgress) }}%</span>
              </div>
              <div class="w-full h-1.5 rounded-[2px] bg-[#0A0A09] overflow-hidden">
                <div class="h-full bg-[#D5FF40] transition-[width,left,transform,background-color,border-color] duration-75" :style="{ width: `${holdProgress}%` }"></div>
              </div>
            </div>
          </div>

          <!-- Lock Lowest Button -->
          <button
            type="button"
            :disabled="!currentNote"
            @click="lockLowestNote"
            class="h-10 px-6 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-xs font-bold flex items-center justify-center gap-2 transition-[background-color,border-color,color,transform] cursor-pointer active:scale-98 disabled:opacity-40 disabled:cursor-not-allowed shadow-sm"
          >
            <span>Kunci Nada Terendah: {{ currentNote || 'Pilih' }}</span>
          </button>
        </div>

        <!-- Piano Visualizer with active lowest key highlighted -->
        <div class="flex flex-col gap-2">
          <div class="text-xs text-[#8E8E93] font-medium">
            Peta Tessitura: Nada Terendah Aktif Terdeteksi pada Tuts {{ currentNote || '...' }}
          </div>

          <div class="w-full bg-[#141413] border border-[#232320] rounded-[10px] p-2.5 overflow-x-auto select-none shadow-inner">
            <div class="relative flex h-[130px] min-w-[880px]">
              <div
                v-for="wk in whiteKeys"
                :key="wk.name"
                @mousedown="triggerKey(wk.name, wk.freq)"
                class="flex-1 flex flex-col justify-end items-center pb-2 cursor-pointer transition-colors relative"
                :class="getWhiteKeyClass(wk)"
              >
                <span
                  v-if="wk.name.startsWith('C') || wk.name === currentNote"
                  class="font-bold text-[9px] sm:text-[10px]"
                >
                  {{ wk.name }}
                </span>
              </div>

              <div
                v-for="bk in blackKeys"
                :key="bk.name"
                @mousedown.stop="triggerKey(bk.name, bk.freq)"
                class="absolute top-0 w-[18px] sm:w-5 h-[76px] rounded-b-[4px] z-20 cursor-pointer transition-colors"
                :style="{ left: `${bk.leftPercent}%` }"
                :class="getBlackKeyClass(bk)"
              ></div>
            </div>
          </div>
        </div>
      </div>

      <!-- ======================================================== -->
      <!-- STAGE 3: STEP 2 HIGHEST (Screen_Tools_07 FigCraft 1:1)   -->
      <!-- ======================================================== -->
      <div v-if="currentStage === 'step2'" class="flex flex-col gap-5">
        <!-- Strip Steps: 2 cards side by side -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <!-- Step 1 Locked Card -->
          <div class="rounded-[10px] bg-[#141413] border border-[#282824] p-4 flex flex-col justify-between">
            <span class="text-[11px] font-medium text-[#8E8E93] block">Langkah 1: Nada Terendah</span>
            <div class="text-xs sm:text-sm font-semibold text-white mt-1 flex items-center gap-1.5">
              <span class="material-symbols-rounded text-[15px] text-[#D5FF40]">check_circle</span>
              <span>{{ lowestNote }} (<span class="font-mono tabular-nums">{{ lowestFreq.toFixed(1) }}</span> Hz, terkunci)</span>
            </div>
          </div>

          <!-- Step 2 Active Card with inline lock button -->
          <div class="rounded-[10px] bg-[#141413] border-[1.5px] border-[#D5FF40] p-4 flex items-center justify-between gap-3">
            <div>
              <span class="text-[11px] font-medium text-[#D5FF40] block">Langkah 2: Nada Tertinggi (Live)</span>
              <div class="text-xs sm:text-sm font-semibold text-white mt-1">
                {{ currentNote || '...' }}
                <span class="text-[#A1A1AA] font-normal ml-1.5">
                  <template v-if="currentFreq > 0">
                    (<span class="font-mono tabular-nums text-white">{{ currentFreq.toFixed(1) }}</span> Hz, stabil)
                  </template>
                  <template v-else>(Merekam)</template>
                </span>
              </div>
            </div>

            <button
              type="button"
              :disabled="!currentNote || !isHigherThanLowest"
              @click="lockHighestNote"
              class="h-9 px-4 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-xs font-bold flex items-center gap-1.5 transition-[background-color,border-color,color,transform] cursor-pointer active:scale-98 disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <span>Kunci Nada Tertinggi: {{ currentNote || '...' }}</span>
            </button>
          </div>
        </div>

        <!-- Piano Visualizer with dynamic spanning tessitura range -->
        <div class="flex flex-col gap-2">
          <div class="text-xs text-[#8E8E93] font-medium">
            Peta Tessitura: Rentang Terbentang Dinamis dari {{ lowestNote }} hingga {{ currentNote || '...' }} ({{ semitonesSpan }} Semitone)
          </div>

          <div class="w-full bg-[#141413] border border-[#232320] rounded-[10px] p-2.5 overflow-x-auto select-none shadow-inner">
            <div class="relative flex h-[130px] min-w-[880px]">
              <div
                v-for="wk in whiteKeys"
                :key="wk.name"
                @mousedown="triggerKey(wk.name, wk.freq)"
                class="flex-1 flex flex-col justify-end items-center pb-2 cursor-pointer transition-colors relative"
                :class="getWhiteKeyClass(wk)"
              >
                <span
                  v-if="wk.name.startsWith('C') || wk.name === lowestNote || wk.name === currentNote"
                  class="font-bold text-[9px] sm:text-[10px]"
                >
                  {{ wk.name }}
                </span>
              </div>

              <div
                v-for="bk in blackKeys"
                :key="bk.name"
                @mousedown.stop="triggerKey(bk.name, bk.freq)"
                class="absolute top-0 w-[18px] sm:w-5 h-[76px] rounded-b-[4px] z-20 cursor-pointer transition-colors"
                :style="{ left: `${bk.leftPercent}%` }"
                :class="getBlackKeyClass(bk)"
              ></div>
            </div>
          </div>
        </div>
      </div>

      <!-- ======================================================== -->
      <!-- STAGE 4: RESULT (Screen_Tools_08 FigCraft 1:1)           -->
      <!-- ======================================================== -->
      <div v-if="currentStage === 'result'" class="flex flex-col gap-5">
        <!-- Tessitura range label & Piano Deck -->
        <div class="flex flex-col gap-2">
          <div class="text-xs font-semibold text-[#D5FF40]">
            Tessitura: {{ lowestNote }} - {{ highestNote }} (<span class="font-mono tabular-nums">{{ semitonesSpan }}</span> semitone, <span class="font-mono tabular-nums">{{ octavesSpan }}</span> oktaf)
          </div>

          <div class="w-full bg-[#141413] border border-[#232320] rounded-[10px] p-2.5 overflow-x-auto select-none shadow-inner">
            <div class="relative flex h-[130px] min-w-[880px]">
              <div
                v-for="wk in whiteKeys"
                :key="wk.name"
                @mousedown="triggerKey(wk.name, wk.freq)"
                class="flex-1 flex flex-col justify-end items-center pb-2 cursor-pointer transition-colors relative"
                :class="getWhiteKeyClass(wk)"
              >
                <span
                  v-if="wk.name.startsWith('C') || wk.name === lowestNote || wk.name === highestNote"
                  class="font-bold text-[9px] sm:text-[10px]"
                >
                  {{ wk.name }}
                </span>
              </div>

              <div
                v-for="bk in blackKeys"
                :key="bk.name"
                @mousedown.stop="triggerKey(bk.name, bk.freq)"
                class="absolute top-0 w-[18px] sm:w-5 h-[76px] rounded-b-[4px] z-20 cursor-pointer transition-colors"
                :style="{ left: `${bk.leftPercent}%` }"
                :class="getBlackKeyClass(bk)"
              ></div>
            </div>
          </div>
        </div>

        <!-- Panel_Fach_Spec: Exact 1:1 with FigCraft Screen_Tools_08 -->
        <div class="rounded-[10px] bg-[#141413] border border-[#282824] p-5 sm:p-6 flex flex-col gap-4 shadow-xl">
          <!-- Top Spec Bar -->
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div class="flex items-center gap-2">
              <span class="text-sm font-medium text-[#8E8E93]">Klasifikasi Fach:</span>
              <span class="text-lg sm:text-xl font-bold text-[#D5FF40] font-sans">{{ currentFach.name }}</span>
            </div>
            <div class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#1A2204] border border-[#3E520A] text-[#D5FF40] text-[11px] font-semibold w-fit">
              <span class="material-symbols-rounded text-[14px]">verified</span>
              <span>Standar Konservatori Terverifikasi</span>
            </div>
          </div>

          <!-- Description -->
          <p class="text-xs text-[#A0A09A] leading-relaxed">
            {{ currentFach.desc }}
          </p>

          <div class="h-px bg-[#282824] w-full"></div>

          <!-- Cols 3: Biometric Metrics, Passaggio, Drill Recommendation -->
          <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
            <!-- Col 1: Rentang Biometrik -->
            <div class="flex flex-col gap-1">
              <span class="text-[11px] font-medium text-[#A1A1AA]">
                Rentang Nada Vokal
              </span>
              <span class="text-sm font-semibold text-white">
                {{ lowestNote }} - {{ highestNote }} (<span class="font-mono tabular-nums">{{ Math.round(lowestFreq) }} - {{ Math.round(highestFreq) }}</span> Hz)
              </span>
              <span class="text-xs text-[#8E8E93]">
                <span class="font-mono tabular-nums">{{ semitonesSpan }}</span> semitone, <span class="font-mono tabular-nums">{{ octavesSpan }}</span> oktaf
              </span>
            </div>

            <!-- Col 2: Passaggio -->
            <div class="flex flex-col gap-1">
              <span class="text-[11px] font-medium text-[#A1A1AA]">
                Titik Transisi Passaggio
              </span>
              <span class="text-sm font-semibold text-white">
                Primo {{ currentFach.primo }}, Secondo {{ currentFach.secondo }}
              </span>
              <span class="text-xs text-[#8E8E93]">
                Zona perpindahan resonansi dada ke kepala
              </span>
            </div>

            <!-- Col 3: Solfeggio Recommendation -->
            <div class="flex flex-col gap-1">
              <span class="text-[11px] font-medium text-[#A1A1AA]">
                Rekomendasi Latihan Awal
              </span>
              <span class="text-sm font-semibold text-white">
                {{ currentFach.drill }}
              </span>
              <span class="text-xs text-[#8E8E93]">
                Penguatan stabilitas sebelum Secondo Passaggio
              </span>
            </div>
          </div>
        </div>

        <!-- Action Buttons -->
        <div class="flex items-center gap-3 pt-1">
          <button
            type="button"
            :disabled="isSaving"
            @click="saveProfileData"
            class="h-10 px-6 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-xs font-bold flex items-center justify-center gap-2 transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-98 disabled:opacity-50"
          >
            <span>{{ isSaving ? 'Menyimpan...' : 'Simpan dan Buka Studio' }}</span>
          </button>

          <button
            type="button"
            @click="resetToBeginning"
            class="h-10 px-5 rounded-[8px] bg-[#141413] hover:bg-[#1E1E1C] border border-[#282824] text-white text-xs font-semibold transition-[background-color,border-color,color,transform] cursor-pointer active:scale-98"
          >
            Ulangi Pengujian
          </button>

          <div v-if="saveSuccess" class="p-2 px-3 rounded-[6px] bg-[#1A2204] border border-[#3E520A] text-[#D5FF40] text-xs font-semibold flex items-center gap-1.5 ml-auto animate-fade-in">
            <span class="material-symbols-rounded text-[15px]">check_circle</span>
            <span>Profil vokal disinkronkan. Mengarahkan ke Studio...</span>
          </div>
        </div>
      </div>

      <!-- ======================================================== -->
      <!-- STAGE 5: INCONCLUSIVE (Screen_Tools_09 FigCraft 1:1)     -->
      <!-- ======================================================== -->
      <div v-if="currentStage === 'inconclusive'" class="flex flex-col gap-5">
        <!-- Alert Banner -->
        <div class="rounded-[8px] bg-[#1C1010] border border-[#EF4444]/30 p-4 flex items-center gap-3 text-red-200">
          <span class="material-symbols-rounded text-[#EF4444] text-[22px] shrink-0">error</span>
          <div class="text-xs">
            <strong class="font-semibold text-white block">Rentang Nada Belum Terdeteksi</strong>
            <span class="text-[#EF4444]">Selisih nada yang direkam terlalu sedikit (&lt; 8 semitone) atau noise latar mengganggu sinyal vokal.</span>
          </div>
        </div>

        <!-- 3 Diagnostic Tips -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div class="rounded-[10px] bg-[#141413] border border-[#282824] p-4 flex flex-col gap-1.5">
            <h4 class="text-xs font-semibold text-white">Tip A: Lakukan Pemanasan Vokal Ringan</h4>
            <p class="text-[11px] text-[#8E8E93] leading-relaxed">
              Lakukan senandung bibir (lip trill) atau vokal 'Ooo' perlahan dari nada rendah ke nada tinggi untuk merilekskan laring sebelum mengulang tes.
            </p>
          </div>

          <div class="rounded-[10px] bg-[#141413] border border-[#282824] p-4 flex flex-col gap-1.5">
            <h4 class="text-xs font-semibold text-white">Tip B: Pastikan Ruangan Hening</h4>
            <p class="text-[11px] text-[#8E8E93] leading-relaxed">
              Hindari suara musik eksternal, bising lalu lintas, atau kipas angin langsung ke arah mikrofon yang dapat menipu deteksi frekuensi dasar.
            </p>
          </div>

          <div class="rounded-[10px] bg-[#141413] border border-[#282824] p-4 flex flex-col gap-1.5">
            <h4 class="text-xs font-semibold text-white">Tips: Posisi dan Jarak Mikrofon</h4>
            <p class="text-[11px] text-[#8E8E93] leading-relaxed">
              Posisikan mikrofon sejajar dengan mulut pada jarak 10–15 cm agar level sinyal audio stabil di atas -30 dBFS tanpa distorsi kliping.
            </p>
          </div>
        </div>

        <!-- Action Row -->
        <div class="flex items-center gap-3">
          <button
            type="button"
            @click="beginStep1"
            class="h-10 px-6 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-xs font-bold transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-98"
          >
            Ulangi Pengujian
          </button>
          <button
            type="button"
            @click="setManualFallbackFach"
            class="h-10 px-5 rounded-[8px] bg-[#141413] hover:bg-[#1E1E1C] border border-[#282824] text-white text-xs font-semibold transition-[background-color,border-color,color,transform] cursor-pointer active:scale-98"
          >
            Pilih Fach Manual
          </button>
        </div>
      </div>

    </main>

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Jangkauan Vokal dan Klasifikasi Suara"
      page-subtitle="Protokol Diagnostik Rentang Nada"
      :status-badge="wizardStep === 'completed' ? 'Tersimpan' : 'Siaga'"
      @close="isNavOpen = false"
    />

  </div>
</template>
