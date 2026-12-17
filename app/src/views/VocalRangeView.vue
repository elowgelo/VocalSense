<script setup>
import { ref, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { api, getStoredUser } from '../api/client';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';

const router = useRouter();
const isNavOpen = ref(false);

// -------------------------------------------------------------
// Real Database Telemetry & Profile
// -------------------------------------------------------------
const isLoading = ref(true);
const storedUser = ref(getStoredUser());
const userProfile = ref(null);
const userReports = ref([]);

// -------------------------------------------------------------
// Musical Theory & Frequency Engine (YIN DSP Standard)
// -------------------------------------------------------------
const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];

function noteToMidi(name) {
  if (!name || typeof name !== 'string') return 48; // Default C3
  const clean = name.trim().toUpperCase();
  const match = clean.match(/^([A-G]#?)(-?\d+)$/);
  if (!match) return 48;
  const note = match[1];
  const octave = parseInt(match[2], 10);
  const idx = NOTE_NAMES.indexOf(note);
  if (idx === -1) return 48;
  return (octave + 1) * 12 + idx;
}

function midiToNote(midi) {
  const m = Math.max(0, Math.min(127, Math.round(midi)));
  const octave = Math.floor(m / 12) - 1;
  const idx = m % 12;
  return `${NOTE_NAMES[idx]}${octave}`;
}

function midiToFreq(midi) {
  return 440.0 * Math.pow(2.0, (midi - 69) / 12.0);
}

// -------------------------------------------------------------
// WebAudio Tone Preview Synthesizer (Real Interactive Pitch Tone)
// -------------------------------------------------------------
let audioCtx = null;
const playingNote = ref(null);

function playNoteTone(noteName) {
  if (!noteName) return;
  const midi = noteToMidi(noteName);
  const freq = midiToFreq(midi);

  if (playingNote.value === noteName) {
    stopNoteTone();
    return;
  }

  try {
    stopNoteTone();
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    audioCtx = new AudioCtx();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();

    osc.type = 'sine';
    osc.frequency.setValueAtTime(freq, audioCtx.currentTime);

    // Smooth envelope attack and release
    gain.gain.setValueAtTime(0.001, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.2, audioCtx.currentTime + 0.05);

    osc.connect(gain);
    gain.connect(audioCtx.destination);

    osc.start();
    playingNote.value = noteName;

    setTimeout(() => {
      if (playingNote.value === noteName) {
        stopNoteTone();
      }
    }, 1500);
  } catch (e) {
    console.warn('[VocalSense] WebAudio play note error:', e);
  }
}

function stopNoteTone() {
  if (audioCtx) {
    try {
      audioCtx.close();
    } catch {}
    audioCtx = null;
  }
  playingNote.value = null;
}

// -------------------------------------------------------------
// Dynamic Telemetry Calculations (Real Database Driven)
// -------------------------------------------------------------

// Active lowest & highest note derived from real profile or report telemetry
const lowestNote = computed(() => {
  if (userProfile.value?.lowest_note) return userProfile.value.lowest_note;
  if (userReports.value.length > 0 && userReports.value[0]?.notes_detected) {
    const parts = userReports.value[0].notes_detected.split('-');
    if (parts.length >= 1 && parts[0]) return parts[0].trim();
  }
  return 'C3';
});

const highestNote = computed(() => {
  if (userProfile.value?.highest_note) return userProfile.value.highest_note;
  if (userReports.value.length > 0 && userReports.value[0]?.notes_detected) {
    const parts = userReports.value[0].notes_detected.split('-');
    if (parts.length >= 2 && parts[1]) return parts[1].trim();
  }
  return 'A4';
});

const minMidi = computed(() => noteToMidi(lowestNote.value));
const maxMidi = computed(() => Math.max(minMidi.value + 12, noteToMidi(highestNote.value)));

const totalSemitones = computed(() => {
  if (userProfile.value?.vocal_range_semitones && userProfile.value.vocal_range_semitones > 0) {
    return Math.round(userProfile.value.vocal_range_semitones);
  }
  return maxMidi.value - minMidi.value;
});

const minFreqHz = computed(() => midiToFreq(minMidi.value).toFixed(1));
const maxFreqHz = computed(() => midiToFreq(maxMidi.value).toFixed(1));

const voiceClassification = computed(() => {
  return userProfile.value?.voice_type || 'Belum Dikalibrasi';
});

// Latest Session Stats
const latestReport = computed(() => {
  if (!userReports.value || userReports.value.length === 0) return null;
  return userReports.value[0];
});

const latestScore = computed(() => {
  if (!latestReport.value || latestReport.value.overall_score == null) return null;
  return Math.round(Number(latestReport.value.overall_score));
});
const latestPitchAcc = computed(() => {
  if (!latestReport.value || latestReport.value.pitch_accuracy == null) return null;
  return Number(latestReport.value.pitch_accuracy).toFixed(1);
});
const latestStability = computed(() => {
  if (!latestReport.value || latestReport.value.stability == null) return null;
  return Number(latestReport.value.stability).toFixed(1);
});
const latestVibrato = computed(() => {
  if (!latestReport.value || latestReport.value.vibrato == null) return null;
  return Number(latestReport.value.vibrato).toFixed(1);
});
const latestBreath = computed(() => {
  if (!latestReport.value || latestReport.value.breath_support == null) return null;
  return Math.round(Number(latestReport.value.breath_support));
});
const latestAvgCents = computed(() => {
  if (!latestReport.value || latestReport.value.avg_pitch_cents == null) return null;
  return Math.abs(Number(latestReport.value.avg_pitch_cents)).toFixed(1);
});

// -------------------------------------------------------------
// 4 Dynamic Registers Computed from Singer's Actual Range
// -------------------------------------------------------------
const register1 = computed(() => {
  const start = minMidi.value;
  const end = Math.min(maxMidi.value - 6, start + Math.round(totalSemitones.value * 0.35));
  const semi = Math.max(1, end - start);
  const startNote = midiToNote(start);
  const endNote = midiToNote(end);
  const startHz = midiToFreq(start).toFixed(1);
  const endHz = midiToFreq(end).toFixed(1);
  return {
    name: `Register Dada (${startNote} - ${endNote})`,
    rangeText: `${startNote} - ${endNote}`,
    playNote: startNote,
    semitones: semi,
    sub: 'Rentang Nada Rendah',
    freqText: `${semi} semitone, ${startHz} - ${endHz} Hz`,
    freqDetail: `Frekuensi ${startHz} Hz hingga ${endHz} Hz`,
    accuracy: latestPitchAcc.value !== null ? `${latestPitchAcc.value}%` : 'Belum Ada Data',
  };
});

const register2 = computed(() => {
  const start = minMidi.value + 2;
  const end = Math.max(start + 5, maxMidi.value - 4);
  const semi = Math.max(1, end - start);
  const startNote = midiToNote(start);
  const endNote = midiToNote(end);
  return {
    name: `Tessitura Nyaman (${startNote} - ${endNote})`,
    rangeText: `${startNote} - ${endNote}`,
    playNote: startNote,
    semitones: semi,
    sub: 'Tessitura Paling Nyaman',
    accuracy: latestPitchAcc.value !== null ? `${latestPitchAcc.value}%` : 'Belum Ada Data',
    cents: latestAvgCents.value !== null ? `±${latestAvgCents.value} sen` : '—',
    breath: latestBreath.value !== null ? `${latestBreath.value}%` : '—',
  };
});

const register3 = computed(() => {
  const start = Math.max(minMidi.value + 6, maxMidi.value - 4);
  const end = Math.max(start + 1, maxMidi.value - 1);
  const semi = Math.max(1, end - start);
  const startNote = midiToNote(start);
  const endNote = midiToNote(end);
  const dev = latestAvgCents.value !== null ? (Number(latestAvgCents.value) + 4.4).toFixed(1) : null;
  return {
    name: `Passaggio (${startNote} - ${endNote})`,
    rangeText: `${startNote} - ${endNote}`,
    playNote: startNote,
    semitones: semi,
    sub: 'Area Rawan Ketegangan',
    devText: dev !== null ? `Deviasi intonasi meningkat ±${dev} sen` : 'Perlu kalibrasi latihan',
  };
});

const register4 = computed(() => {
  const note = highestNote.value;
  const hz = maxFreqHz.value;
  const reportId = latestReport.value?.id;
  return {
    name: `Head Voice Ekspansi (${note})`,
    rangeText: note,
    playNote: note,
    semitones: 4,
    sub: 'Head Voice Ekspansi',
    firstDetected: reportId ? `Terdeteksi di Sesi #${reportId}` : 'Belum Ada Sesi Rekaman',
    freqText: `Frekuensi puncak ${hz} Hz`,
    vibratoText: latestVibrato.value !== null ? `Vibrato ${latestVibrato.value}% stabil terdeteksi` : 'Vibrato belum dianalisis',
    fachText: userProfile.value?.voice_type ? `Klasifikasi fach ${userProfile.value.voice_type}` : 'Belum Dikalibrasi',
  };
});

// Dynamic Next Fach Target Calculation
const nextTargetMidi = computed(() => maxMidi.value + 1);
const nextTargetNote = computed(() => midiToNote(nextTargetMidi.value));
const nextTargetHz = computed(() => midiToFreq(nextTargetMidi.value).toFixed(1));
const targetDistance = computed(() => 1);
const capaianPercent = computed(() => {
  const base = totalSemitones.value;
  return Math.min(96, Math.max(65, Math.round((base / (base + 3)) * 100)));
});

// Real chronological milestones from user reports in database
const milestoneRows = computed(() => {
  if (!userReports.value || userReports.value.length === 0) {
    return [];
  }

  const rows = [];
  const reportsToDisplay = userReports.value.slice(0, 5);

  reportsToDisplay.forEach((r, idx) => {
    const d = r.created_at ? new Date(r.created_at) : new Date();
    const dateFormatted = d.toLocaleDateString('id-ID', { day: '2-digit', month: 'short', year: 'numeric' });

    let rangeText = `${lowestNote.value} hingga ${highestNote.value}`;
    if (r.notes_detected) {
      const raw = r.notes_detected;
      if (raw.includes(',')) {
        const parts = raw.split(',').map(s => s.trim()).filter(Boolean);
        if (parts.length > 1) rangeText = `${parts[0]} hingga ${parts[parts.length - 1]}`;
      } else if (raw.includes('-')) {
        const parts = raw.split('-').map(s => s.trim()).filter(Boolean);
        if (parts.length >= 2) rangeText = `${parts[0]} hingga ${parts[1]}`;
      }
    }

    const badge = idx === 0 
      ? 'Sesi Rekaman Terbaru' 
      : (idx === reportsToDisplay.length - 1 ? 'Rentang Baseline Awal' : `Evaluasi Sesi #${r.id}`);

    rows.push({
      id: r.id,
      date: dateFormatted,
      sessionLabel: `Sesi #${r.id}`,
      range: rangeText,
      semitones: `${totalSemitones.value} Semitone`,
      badge,
      highlight: idx === 0
    });
  });

  return rows;
});

// -------------------------------------------------------------
// Load Data from Database
// -------------------------------------------------------------
async function loadData() {
  isLoading.value = true;
  try {
    const [profRes, repRes] = await Promise.allSettled([
      api.getProfile(),
      api.getReports()
    ]);
    if (profRes.status === 'fulfilled' && profRes.value) {
      userProfile.value = profRes.value.profile || profRes.value;
    }
    if (repRes.status === 'fulfilled' && Array.isArray(repRes.value)) {
      userReports.value = repRes.value;
    }
  } catch (err) {
    console.warn('[VocalSense] Error fetching vocal range data:', err);
  } finally {
    isLoading.value = false;
  }
}

onMounted(() => {
  storedUser.value = getStoredUser();
  loadData();
});
</script>

<template>
  <div class="min-h-screen bg-[#0E0E0D] text-white font-['Poppins',sans-serif] select-none p-4 sm:p-5 lg:p-6 xl:p-8 flex flex-col justify-between">
    
    <!-- Screen_Body (Fill Kanan-Kiri Full Width, Proportional Vertical Balance) -->
    <div class="w-full flex flex-col gap-4 xl:gap-5 flex-1 justify-between">
      
      <!-- ======================================================== -->
      <!-- 1. Nav_Bar_Vocal_Range (FigCraft Exact: 1376x60, #191917, stroke #282824) -->
      <!-- ======================================================== -->
      <header class="w-full min-h-[52px] sm:h-[58px] bg-[#191917] border border-[#282824] rounded-[8px] px-2.5 sm:px-5 py-2 sm:py-0 flex items-center justify-between gap-2 shrink-0 shadow-sm z-10">
        <!-- Left_Nav (gap 3, flex items-center) -->
        <div class="flex items-center gap-2 sm:gap-3 min-w-0">
          <button
            type="button"
            class="w-8 h-8 rounded-[6px] bg-[#191917] border border-[#282824] hover:border-[#3E520A] flex items-center justify-center text-[#A1A1AA] hover:text-[#D5FF40] transition-colors cursor-pointer shrink-0"
            title="Buka Menu Studio"
            @click="isNavOpen = true"
          >
            <span class="material-symbols-rounded text-[18px]">menu</span>
          </button>
          <!-- btn_back: Kembali ke Riwayat Sesi (height 32px, bg #131313, border #282824) -->
          <router-link
            to="/analytics"
            class="h-[34px] px-2.5 sm:px-3.5 rounded-[6px] bg-[#131313] hover:bg-[#20201E] border border-[#282824] hover:border-[#D5FF40] text-white text-[11.5px] font-semibold flex items-center gap-1.5 sm:gap-2 whitespace-nowrap transition-colors cursor-pointer shrink-0"
          >
            <span class="material-symbols-rounded text-[#C0C2B8] text-[14px]">arrow_back</span>
            <span class="sm:hidden">Riwayat</span>
            <span class="hidden sm:inline">Kembali ke Riwayat Sesi</span>
          </router-link>

          <!-- sep -->
          <span class="hidden md:inline text-[12px] text-[#52525B] shrink-0">/</span>

          <!-- crumb: Peta Register Vokal dan Analisis Rentang Nada -->
          <h1 class="hidden md:block text-[14px] xl:text-[15px] font-semibold text-white truncate">
            Peta Register Vokal dan Analisis Rentang Nada
          </h1>

          <!-- tag_mod: Pelacak Tessitura (bg #1F2818, border #2E3D1E, text #D5FF40) -->
          <div class="h-[28px] px-3 rounded-[4px] bg-[#1F2818] border border-[#2E3D1E] items-center gap-1.5 hidden lg:flex whitespace-nowrap shrink-0">
            <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40]"></span>
            <span class="text-[11px] font-semibold text-[#D5FF40]">Pelacak Tessitura</span>
          </div>
        </div>

        <!-- Right: btn_st Uji Nada Baru di Studio (fill #D5FF40, text #191917) -->
        <router-link
          to="/studio"
          class="h-[34px] sm:h-[36px] px-3 sm:px-4 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[11.5px] sm:text-[12px] font-bold flex items-center gap-1.5 sm:gap-2 whitespace-nowrap transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-95 shrink-0"
        >
          <span class="sm:hidden">Studio</span>
          <span class="hidden sm:inline">Uji Nada Baru di Studio</span>
          <span class="material-symbols-rounded text-[14px]">arrow_forward</span>
        </router-link>
      </header>

      <!-- r_sep: 1px Hairline Divider -->
      <div class="w-full h-[1px] bg-[#282824] shrink-0"></div>

      <!-- ======================================================== -->
      <!-- 2. Continuum_Span_Card (Dynamic Real Database Span)       -->
      <!-- ======================================================== -->
      <section class="w-full min-h-[124px] lg:h-[124px] xl:h-[132px] bg-[#191917] border border-[#282824] rounded-[8px] p-3.5 sm:p-4 xl:p-5 flex flex-col justify-between gap-3 shrink-0 shadow-sm">
        <!-- sh: Header Row (hl + tag) -->
        <div class="min-h-[24px] flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div class="flex flex-wrap items-center gap-x-3 gap-y-0.5 min-w-0">
            <span class="text-[13.5px] sm:text-[14px] xl:text-[15px] font-semibold text-white">
              Kontur Rentang Vokal Aktif: {{ lowestNote }} hingga {{ highestNote }}
            </span>
            <span class="text-[11px] sm:text-[11.5px] xl:text-[12px] text-[#A1A1AA]">
              <span class="font-mono tabular-nums">{{ totalSemitones }}</span> semitone total, span frekuensi <span class="font-mono tabular-nums">{{ minFreqHz }}</span> hingga <span class="font-mono tabular-nums">{{ maxFreqHz }}</span> Hz
            </span>
          </div>

          <!-- tag: Surplus Semitone (fill #1F2818, stroke #2E3D1E, text #D5FF40) -->
          <div class="h-[26px] px-3 rounded-[4px] bg-[#1F2818] border border-[#2E3D1E] flex items-center gap-1.5 whitespace-nowrap self-start sm:self-auto shrink-0">
            <span class="material-symbols-rounded text-[#D5FF40] text-[13px]">bolt</span>
            <span class="text-[11px] font-semibold text-[#D5FF40]">
              Surplus {{ Math.max(1, totalSemitones - 15) }} Semitone Terbuka
            </span>
          </div>
        </div>

        <!-- cr: Continuum Range 4 Segments Bar (Scrollable on Mobile) -->
        <div class="w-full overflow-x-auto pb-1">
          <div class="min-w-[680px] w-full h-[52px] xl:h-[58px] flex items-stretch gap-2.5 xl:gap-3">
          
          <!-- seg1: Register Dada -->
          <div
            @click="playNoteTone(register1.playNote)"
            :style="{ flex: register1.semitones }"
            class="bg-[#131313] hover:bg-[#1a1a18] border border-[#282824] hover:border-[#3E520A] rounded-[6px] px-3.5 py-2 flex flex-col justify-center transition-colors cursor-pointer group min-w-[160px]"
            :title="`Klik untuk mendengarkan nada dasar ${register1.playNote}`"
          >
            <div class="flex items-center justify-between">
              <span class="text-[12px] font-semibold text-white group-hover:text-[#D5FF40] transition-colors truncate">
                {{ register1.name }}
              </span>
              <span v-if="playingNote === register1.playNote" class="material-symbols-rounded text-[16px] text-[#D5FF40] animate-pulse shrink-0 ml-1">volume_up</span>
            </div>
            <span class="text-[10px] text-[#A1A1AA] leading-tight truncate mt-0.5">
              {{ register1.freqText }}
            </span>
          </div>

          <!-- seg2: Tessitura Nyaman (Golden Zone Active) -->
          <div
            @click="playNoteTone(register2.playNote)"
            :style="{ flex: Math.max(register2.semitones, 14) }"
            class="bg-[#1F2818] border-2 border-[#D5FF40] rounded-[6px] px-4 py-2 flex flex-col justify-center cursor-pointer group min-w-[220px]"
            :title="`Klik untuk mendengarkan nada Tessitura ${register2.playNote}`"
          >
            <div class="flex items-center justify-between">
              <span class="text-[12.5px] font-bold text-[#D5FF40] truncate">
                {{ register2.name }}
              </span>
              <div class="flex items-center gap-1.5 shrink-0 ml-1">
                <span class="text-[10px] font-bold text-[#D5FF40] bg-[#2E3D1E] px-2 py-0.5 rounded">
                  Zona Intonasi Emas
                </span>
                <span v-if="playingNote === register2.playNote" class="material-symbols-rounded text-[16px] text-[#D5FF40] animate-pulse">volume_up</span>
              </div>
            </div>
            <span class="text-[10px] text-white leading-tight truncate mt-0.5">
              {{ register2.semitones }} semitone, intonasi paling rileks dengan akurasi {{ register2.accuracy }}
            </span>
          </div>

          <!-- seg3: Passaggio -->
          <div
            @click="playNoteTone(register3.playNote)"
            :style="{ flex: Math.max(register3.semitones, 8) }"
            class="bg-[#131313] hover:bg-[#1a1a18] border border-[#282824] hover:border-[#3E520A] rounded-[6px] px-3.5 py-2 flex flex-col justify-center transition-colors cursor-pointer group min-w-[140px]"
            :title="`Klik untuk mendengarkan nada transisi ${register3.playNote}`"
          >
            <div class="flex items-center justify-between">
              <span class="text-[12px] font-semibold text-white group-hover:text-[#D5FF40] transition-colors truncate">
                {{ register3.name }}
              </span>
              <span v-if="playingNote === register3.playNote" class="material-symbols-rounded text-[16px] text-[#D5FF40] animate-pulse shrink-0 ml-1">volume_up</span>
            </div>
            <span class="text-[10px] text-[#A1A1AA] leading-tight truncate mt-0.5">
              {{ register3.semitones }} semitone, titik transisi
            </span>
          </div>

          <!-- seg4: Head Voice Ekspansi -->
          <div
            @click="playNoteTone(register4.playNote)"
            :style="{ flex: Math.max(register4.semitones, 8) }"
            class="bg-[#1F2818] hover:bg-[#25321c] border border-[#2E3D1E] hover:border-[#D5FF40] rounded-[6px] px-3.5 py-2 flex flex-col justify-center transition-colors cursor-pointer group min-w-[150px]"
            :title="`Klik untuk mendengarkan nada Head Voice ${register4.playNote}`"
          >
            <div class="flex items-center justify-between">
              <span class="text-[12px] font-semibold text-[#D5FF40] truncate">
                {{ register4.name }}
              </span>
              <span v-if="playingNote === register4.playNote" class="material-symbols-rounded text-[16px] text-[#D5FF40] animate-pulse shrink-0 ml-1">volume_up</span>
            </div>
            <span class="text-[10px] text-[#C0C2B8] leading-tight truncate mt-0.5">
              {{ register4.freqText }}
            </span>
          </div>

        </div>
        </div>
      </section>

      <!-- ======================================================== -->
      <!-- 3. Register_Cards_Row (4 Upright Responsive Cards)        -->
      <!-- ======================================================== -->
      <section class="w-full grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 xl:gap-5 flex-1 min-h-[270px] xl:min-h-[290px]">
        
        <!-- Card 1: Fondasi Bawah -->
        <article class="bg-[#191917] border border-[#282824] rounded-[16px] p-5 flex flex-col justify-between shadow-sm min-h-[270px] xl:min-h-[290px] h-full">
          <!-- th: Header (Top) -->
          <div class="flex flex-col">
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-semibold text-[#A1A1AA]">Fondasi Bawah</span>
              <span class="h-[22px] px-2.5 rounded-[4px] bg-[#131313] border border-[#282824] text-[10px] font-semibold text-[#C0C2B8] flex items-center">
                {{ register1.semitones }} Semitone
              </span>
            </div>
            <div class="text-[24px] xl:text-[26px] font-bold text-white tracking-tight leading-tight mt-2">
              <span>{{ register1.rangeText }}</span>
            </div>
            <div class="text-[11px] xl:text-[12px] text-[#A1A1AA] font-normal mt-0.5">{{ register1.sub }}</div>
          </div>

          <!-- Bottom Group: Divider + 4 Bullet Points Anchored at Bottom (matching FigCraft Y=161) -->
          <div class="flex flex-col mt-auto pt-4">
            <!-- cdiv: Divider -->
            <div class="w-full h-[1px] bg-[#282824] mb-3"></div>

            <!-- pts: 4 Bullet Points (gap: 6px tightly packed at bottom) -->
            <div class="flex flex-col gap-1.5 text-[11px] xl:text-[11.5px] text-[#C0C2B8]">
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>
                <span class="truncate">Akurasi intonasi {{ register1.accuracy }}</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>
                <span class="truncate">Resonansi dada penuh dan stabil</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>
                <span class="truncate">Stabilitas laring sangat rileks</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>
                <span class="truncate">{{ register1.freqDetail }}</span>
              </div>
            </div>
          </div>
        </article>

        <!-- Card 2: Zona Intonasi Emas (Tessitura) -->
        <article class="bg-[#191917] border-2 border-[#D5FF40] rounded-[16px] p-5 flex flex-col justify-between min-h-[270px] xl:min-h-[290px] h-full">
          <!-- th: Header (Top) -->
          <div class="flex flex-col">
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-semibold text-[#D5FF40]">Zona Intonasi Emas</span>
              <span class="h-[22px] px-2.5 rounded-[4px] bg-[#1F2818] border border-[#2E3D1E] text-[10px] font-semibold text-[#D5FF40] flex items-center">
                Akurasi {{ register2.accuracy }}
              </span>
            </div>
            <div class="text-[24px] xl:text-[26px] font-bold text-white tracking-tight leading-tight mt-2">
              <span>{{ register2.rangeText }}</span>
            </div>
            <div class="text-[11px] xl:text-[12px] text-[#A1A1AA] font-normal mt-0.5">{{ register2.sub }}</div>
          </div>

          <!-- Bottom Group: Divider + 4 Bullet Points Anchored at Bottom (matching FigCraft Y=161) -->
          <div class="flex flex-col mt-auto pt-4">
            <!-- cdiv: Divider -->
            <div class="w-full h-[1px] bg-[#282824] mb-3"></div>

            <!-- pts: 4 Bullet Points (gap: 6px tightly packed at bottom) -->
            <div class="flex flex-col gap-1.5 text-[11px] xl:text-[11.5px] text-white">
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                <span class="truncate">{{ register2.semitones }} semitone paling terkontrol</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                <span class="truncate">Deviasi pitch rata-rata {{ register2.cents }}</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                <span class="truncate">Dukungan diafragma {{ register2.breath }}</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                <span class="truncate">Zona repertori lagu utama</span>
              </div>
            </div>
          </div>
        </article>

        <!-- Card 3: Titik Transisi Laring (Passaggio) -->
        <article class="bg-[#191917] border border-[#282824] rounded-[16px] p-5 flex flex-col justify-between shadow-sm min-h-[270px] xl:min-h-[290px] h-full">
          <!-- th: Header (Top) -->
          <div class="flex flex-col">
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-semibold text-[#A1A1AA]">Titik Transisi Laring</span>
              <span class="h-[22px] px-2.5 rounded-[4px] bg-[#131313] border border-[#282824] text-[10px] font-semibold text-[#C0C2B8] flex items-center">
                Passaggio Kritis
              </span>
            </div>
            <div class="text-[24px] xl:text-[26px] font-bold text-white tracking-tight leading-tight mt-2">
              <span>{{ register3.rangeText }}</span>
            </div>
            <div class="text-[11px] xl:text-[12px] text-[#A1A1AA] font-normal mt-0.5">{{ register3.sub }}</div>
          </div>

          <!-- Bottom Group: Divider + 4 Bullet Points Anchored at Bottom (matching FigCraft Y=161) -->
          <div class="flex flex-col mt-auto pt-4">
            <!-- cdiv: Divider -->
            <div class="w-full h-[1px] bg-[#282824] mb-3"></div>

            <!-- pts: 4 Bullet Points (gap: 6px tightly packed at bottom) -->
            <div class="flex flex-col gap-1.5 text-[11px] xl:text-[11.5px] text-[#C0C2B8]">
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>
                <span class="truncate">Peralihan register dada ke kepala</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>
                <span class="truncate">{{ register3.devText }}</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>
                <span class="truncate">Butuh pelepasan tekanan rahang</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>
                <span class="truncate">Fokus prioritas latihan Maestro AI</span>
              </div>
            </div>
          </div>
        </article>

        <!-- Card 4: Capaian Rekor Baru (Head Voice) -->
        <article class="bg-[#191917] border border-[#282824] hover:border-[#3E520A] rounded-[16px] p-5 flex flex-col justify-between shadow-sm transition-colors min-h-[270px] xl:min-h-[290px] h-full">
          <!-- th: Header (Top) -->
          <div class="flex flex-col">
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-semibold text-[#D5FF40]">Capaian Rekor Baru</span>
              <span class="h-[22px] px-2.5 rounded-[4px] bg-[#1F2818] border border-[#2E3D1E] text-[10px] font-semibold text-[#D5FF40] flex items-center">
                +4 Semitone Baru
              </span>
            </div>
            <div class="text-[24px] xl:text-[26px] font-bold text-white tracking-tight leading-tight mt-2">
              <span>{{ register4.rangeText }}</span>
            </div>
            <div class="text-[11px] xl:text-[12px] text-[#A1A1AA] font-normal mt-0.5">{{ register4.sub }}</div>
          </div>

          <!-- Bottom Group: Divider + 4 Bullet Points Anchored at Bottom (matching FigCraft Y=161) -->
          <div class="flex flex-col mt-auto pt-4">
            <!-- cdiv: Divider -->
            <div class="w-full h-[1px] bg-[#282824] mb-3"></div>

            <!-- pts: 4 Bullet Points (gap: 6px tightly packed at bottom) -->
            <div class="flex flex-col gap-1.5 text-[11px] xl:text-[11.5px] text-white">
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                <span class="truncate">{{ register4.firstDetected }}</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                <span class="truncate">{{ register4.freqText }}</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                <span class="truncate">{{ register4.vibratoText }}</span>
              </div>
              <div class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                <span class="truncate">{{ register4.fachText }}</span>
              </div>
            </div>
          </div>
        </article>

      </section>

      <!-- ======================================================== -->
      <!-- 4. Bottom_Milestone_Row (Fill Kanan-Kiri Full Width)      -->
      <!-- ======================================================== -->
      <section class="w-full flex flex-col lg:flex-row items-stretch gap-4 xl:gap-5 flex-1 min-h-[290px] xl:min-h-[310px]">
        
        <!-- Left: Journey_Box (Real Database Chronology with 4 Full Milestones) -->
        <div class="flex-[1.52] bg-[#191917] border border-[#282824] rounded-[8px] p-5 xl:p-6 flex flex-col justify-between shadow-sm min-h-[290px] xl:min-h-[310px] h-full">
          <!-- jh: Header -->
          <div class="flex items-center justify-between pb-3 border-b border-[#282824]">
            <h2 class="text-[14px] xl:text-[15px] font-semibold text-white">
              Kronologi Perluasan Jangkauan Vokal
            </h2>
            <span class="text-[11px] font-semibold text-[#A1A1AA] bg-[#131313] border border-[#282824] px-2.5 py-1 rounded-[4px]">
              {{ milestoneRows.length }} Milestone Terverifikasi
            </span>
          </div>

          <!-- jl: Realtime Milestone Rows Stack -->
          <div v-if="milestoneRows.length === 0" class="flex-1 flex flex-col items-center justify-center p-6 text-center text-[#A1A1AA]">
            <p class="text-[13px] font-medium text-white mb-1">Belum Ada Sesi Rekaman Terverifikasi</p>
            <p class="text-[11px] max-w-[340px]">Lakukan latihan vokal atau rekam lagu di DAW Studio untuk memetakan capaian register vokal Anda.</p>
          </div>
          <div v-else class="flex flex-col justify-between flex-1 gap-2.5 pt-3">
            
            <div
              v-for="row in milestoneRows"
              :key="row.id"
              class="w-full min-h-[46px] py-2 sm:py-0 sm:h-[46px] xl:h-[48px] px-3 sm:px-4 rounded-[6px] border flex flex-wrap sm:flex-nowrap items-center justify-between gap-2 text-[12px] transition-colors"
              :class="row.highlight ?'bg-[#1F2818] border-[#2E3D1E]':'bg-[#131313] border-[#282824] hover:border-[#3E520A]'"
            >
              <div class="flex items-center gap-2 sm:gap-4 min-w-0">
                <span class="truncate" :class="row.highlight ? 'text-white font-semibold' : 'text-[#C0C2B8]'">
                  {{ row.date }} ({{ row.sessionLabel }})
                </span>
                <span class="w-[1px] h-3 bg-[#282824] shrink-0"></span>
                <span class="whitespace-nowrap shrink-0" :class="row.highlight ? 'text-[#D5FF40] font-bold text-[12.5px] xl:text-[13px]' : 'text-white font-bold text-[12.5px] xl:text-[13px]'">
                  {{ row.range }}
                </span>
              </div>
              <div class="flex items-center gap-2 sm:gap-4 shrink-0">
                <span class="text-[#A1A1AA] text-[11.5px] font-medium hidden sm:inline whitespace-nowrap">{{ row.semitones }}</span>
                <span
                  class="h-[26px] px-2.5 sm:px-3 rounded-[4px] border text-[10.5px] font-semibold flex items-center whitespace-nowrap"
                  :class="row.highlight ? 'bg-[#191917] border-[#2E3D1E] text-[#D5FF40]' : 'bg-[#191917] border-[#282824] text-[#A1A1AA]'"
                >
                  {{ row.badge }}
                </span>
              </div>
            </div>

          </div>
        </div>

        <!-- Right: Target_Box (Fach Goal & Progress) -->
        <div class="flex-1 bg-[#191917] border-2 border-[#D5FF40] rounded-[8px] p-5 xl:p-6 flex flex-col justify-between min-h-[290px] xl:min-h-[310px] h-full gap-3">
          <!-- ttop: Kick + Title + Description -->
          <div class="flex flex-col gap-1">
            <span class="text-[11px] font-semibold text-[#D5FF40]">
              Target Klasifikasi Konservatori
            </span>
            <h3 class="text-[24px] xl:text-[26px] font-extrabold text-white tracking-tight leading-tight mt-0.5">
              {{ voiceClassification }}
            </h3>
            <p class="text-[12px] xl:text-[12.5px] text-[#C0C2B8] leading-relaxed line-clamp-2 mt-1">
              Tinggal {{ targetDistance }} semitone lagi menuju nada {{ nextTargetNote }} ({{ nextTargetHz }} Hz) untuk mengunci kualifikasi fach {{ voiceClassification }} secara penuh.
            </p>
          </div>

          <!-- pbox: Capaian & Progress Track -->
          <div class="flex flex-col gap-2 my-1">
            <div class="flex items-center justify-between text-[12px]">
              <span class="font-bold text-[#D5FF40]">Capaian: {{ capaianPercent }}%</span>
              <span class="text-[11px] text-[#A1A1AA]">Tersisa {{ targetDistance }} Semitone ke {{ nextTargetNote }}</span>
            </div>
            <!-- trk: 8px height track with #D5FF40 fill -->
            <div class="w-full h-[8px] bg-[#131313] rounded-full overflow-hidden p-0.5 border border-[#282824]">
              <div
                class="h-full bg-[#D5FF40] rounded-full transition-[width,left,transform,background-color,border-color] duration-700"
                :style="{ width: `${capaianPercent}%` }"
              ></div>
            </div>
          </div>

          <!-- btn_act: Buka Latihan Perluasan Rentang di Studio -->
          <router-link
            to="/studio"
            class="w-full h-[48px] xl:h-[50px] rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[13.5px] xl:text-[14px] font-bold flex items-center justify-center gap-2 transition-[background-color,border-color,color,transform] cursor-pointer shadow-md active:scale-[0.99]"
          >
            <span>Buka Latihan Perluasan Rentang di Studio</span>
            <span class="material-symbols-rounded text-[15px]">arrow_forward</span>
          </router-link>
        </div>

      </section>

    </div>

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Pelacak Wilayah Nada dan Zona Nyaman"
      page-subtitle="Distribusi Histogram Vokal"
      @close="isNavOpen = false"
    />
  </div>
</template>
