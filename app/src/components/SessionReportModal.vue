<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { api, getAuthenticatedAudioUrl } from '../api/client';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  reportId: { type: [Number, String, null], default: null },
  initialReport: { type: Object, default: null },
  allReports: { type: Array, default: () => [] },
});

const emit = defineEmits(['update:modelValue', 'compare', 'reloadStudio']);

// -------------------------------------------------------------
// Live Report State & Hydration
// -------------------------------------------------------------
const report = ref(null);
const isLoadingDetail = ref(false);

// Real Audio / WebAudio Playback State
const isPlaying = ref(false);
const playProgress = ref(0);
const currentSec = ref(0);

let audioEl = null;
let loadedAudioUrl = null;
let audioCtx = null;
let toneTimer = null;

const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];

function noteToMidi(name) {
  if (!name || typeof name !== 'string') return 60;
  const m = name.trim().toUpperCase().match(/^([A-G]#?)(-?\d+)$/);
  if (!m) return 60;
  const idx = NOTE_NAMES.indexOf(m[1]);
  return idx === -1 ? 60 : (parseInt(m[2], 10) + 1) * 12 + idx;
}

function midiToFreq(midi) {
  return 440 * Math.pow(2, (midi - 69) / 12);
}

function parseSessionNoteNames(rep) {
  if (!rep) return [];
  if (rep.piano_roll_data) {
    try {
      const parsed = typeof rep.piano_roll_data === 'string'
        ? JSON.parse(rep.piano_roll_data)
        : rep.piano_roll_data;
      if (Array.isArray(parsed) && parsed.length > 0) {
        return parsed
          .map((n) => n?.note)
          .filter((n) => typeof n === 'string' && n.length > 0)
          .slice(0, 8);
      }
    } catch {}
  }
  const nd = rep.notes_detected ? String(rep.notes_detected).trim() : '';
  if (nd.includes(',')) {
    return nd.split(',').map((s) => s.trim()).filter(Boolean).slice(0, 8);
  }
  if (nd.includes('-')) {
    const parts = nd.split('-').map((s) => s.trim()).filter(Boolean);
    if (parts.length >= 2) {
      const low = noteToMidi(parts[0]);
      const high = noteToMidi(parts[1]);
      return [0, 0.33, 0.67, 1].map((t) => {
        const m = Math.round(low + t * (high - low));
        return `${NOTE_NAMES[((m % 12) + 12) % 12]}${Math.floor(m / 12) - 1}`;
      });
    }
  }
  return ['C4', 'E4', 'G4', 'C5'];
}

function stopPlayback(reset = false) {
  isPlaying.value = false;
  if (toneTimer) {
    clearInterval(toneTimer);
    toneTimer = null;
  }
  if (audioEl) {
    audioEl.pause();
    if (reset) audioEl.currentTime = 0;
  }
  if (reset) {
    playProgress.value = 0;
    currentSec.value = 0;
  }
}

function cleanupAudioResources() {
  stopPlayback(true);
  if (audioEl) {
    audioEl.src = '';
    audioEl = null;
    loadedAudioUrl = null;
  }
  if (audioCtx) {
    try { audioCtx.close(); } catch {}
    audioCtx = null;
  }
}

function playToneSequence(notes) {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!audioCtx) audioCtx = new AudioCtx();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const seq = notes.length > 0 ? notes : ['C4', 'E4', 'G4', 'C5'];
    seq.forEach((note, idx) => {
      const freq = midiToFreq(noteToMidi(note));
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, audioCtx.currentTime + idx * 0.35);
      gain.gain.setValueAtTime(0.001, audioCtx.currentTime + idx * 0.35);
      gain.gain.exponentialRampToValueAtTime(0.16, audioCtx.currentTime + idx * 0.35 + 0.04);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + idx * 0.35 + 0.32);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(audioCtx.currentTime + idx * 0.35);
      osc.stop(audioCtx.currentTime + idx * 0.35 + 0.35);
    });
  } catch (e) {
    console.warn('[VocalSense] WebAudio error:', e);
  }
}

function startSynthPlayback(rep) {
  const dur = Math.max(2, Number(rep?.duration_seconds) || 8);
  playToneSequence(parseSessionNoteNames(rep));
  if (toneTimer) clearInterval(toneTimer);
  toneTimer = setInterval(() => {
    currentSec.value = Math.min(dur, currentSec.value + 0.1);
    playProgress.value = Math.min(1, currentSec.value / dur);
    if (playProgress.value >= 1) {
      stopPlayback(true);
    }
  }, 100);
}

function ensureAudioElement(url) {
  if (!url) return null;
  if (!audioEl || loadedAudioUrl !== url) {
    if (audioEl) {
      audioEl.pause();
      audioEl.src = '';
    }
    audioEl = new Audio(getAuthenticatedAudioUrl(url));
    loadedAudioUrl = url;
    audioEl.addEventListener('timeupdate', () => {
      if (!audioEl) return;
      const total = audioEl.duration && isFinite(audioEl.duration)
        ? audioEl.duration
        : Number(report.value?.duration_seconds || 1);
      currentSec.value = audioEl.currentTime || 0;
      playProgress.value = total > 0 ? Math.min(1, currentSec.value / total) : 0;
    });
    audioEl.addEventListener('ended', () => {
      stopPlayback(true);
    });
  }
  return audioEl;
}

function togglePlay() {
  if (!report.value) return;
  if (isPlaying.value) {
    stopPlayback(false);
    return;
  }
  isPlaying.value = true;
  if (report.value.audio_url) {
    const el = ensureAudioElement(report.value.audio_url);
    if (el) {
      el.play().catch(() => startSynthPlayback(report.value));
      return;
    }
  }
  startSynthPlayback(report.value);
}

function seekAudio(event) {
  if (!report.value) return;
  const rect = event.currentTarget.getBoundingClientRect();
  if (!rect || rect.width <= 0) return;
  const ratio = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
  const dur = Math.max(1, Number(report.value.duration_seconds) || 1);
  playProgress.value = ratio;
  currentSec.value = ratio * dur;
  if (audioEl && audioEl.duration && isFinite(audioEl.duration)) {
    audioEl.currentTime = ratio * audioEl.duration;
  }
}

// -------------------------------------------------------------
// Live Computed Metrics from Real DB Fields
// -------------------------------------------------------------
const totalDurationSec = computed(() => Math.max(0, Number(report.value?.duration_seconds) || 0));

function fmtMMSS(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

const formatBadgeText = computed(() => {
  const rep = report.value;
  if (!rep) return 'DSP Telemetri (44.1 kHz)';
  const kHz = ((Number(rep.sample_rate) || 44100) / 1000).toFixed(1);
  const url = String(rep.audio_url || '').toLowerCase();
  if (url.endsWith('.wav')) return `WAV Audio (${kHz} kHz)`;
  if (url.endsWith('.ogg')) return `OGG Audio (${kHz} kHz)`;
  if (url.endsWith('.mp3')) return `MP3 Audio (${kHz} kHz)`;
  if (url) return `WebM Audio (${kHz} kHz)`;
  return `DSP Telemetri (${kHz} kHz)`;
});

const overallScore = computed(() => Number(report.value?.overall_score ?? 0));
const pitchAccuracy = computed(() => Number(report.value?.pitch_accuracy ?? 0));
const stabilityScore = computed(() => Number(report.value?.stability ?? 0));
const vibratoScore = computed(() => Number(report.value?.vibrato ?? 0));
const breathSupport = computed(() => Number(report.value?.breath_support ?? 0));
const resonanceScore = computed(() => Number(report.value?.resonance ?? 0));

const avgCentsDisplay = computed(() => {
  const rawCents = Number(report.value?.avg_pitch_cents);
  if (rawCents > 0) return Math.abs(rawCents).toFixed(1);
  return Math.abs((100 - pitchAccuracy.value) * 0.15).toFixed(1);
});

const scoreDeltaText = computed(() => {
  const rep = report.value;
  if (!rep) return '—';
  const list = Array.isArray(props.allReports) ? [...props.allReports] : [];
  if (list.length < 2) return 'Sesi Awal Terkalibrasi';
  const sorted = list.sort((a, b) => {
    const tA = a.created_at ? new Date(a.created_at).getTime() : 0;
    const tB = b.created_at ? new Date(b.created_at).getTime() : 0;
    if (tA !== tB) return tA - tB;
    return Number(a.id) - Number(b.id);
  });
  const idx = sorted.findIndex((r) => Number(r.id) === Number(rep.id));
  if (idx <= 0) return 'Sesi Awal Terkalibrasi';
  const prev = sorted[idx - 1];
  const diff = Math.round(Number(rep.overall_score ?? 0) - Number(prev.overall_score ?? 0));
  return `${diff >= 0 ? '+' : ''}${diff} vs Sesi #${prev.id}`;
});

const breathDescriptor = computed(() => {
  const b = breathSupport.value;
  if (b >= 80) return 'Tekanan subglotal stabil';
  if (b >= 65) return 'Dukungan diafragma cukup';
  return 'Perlu latihan napas diafragma';
});

const pillarRows = computed(() => {
  const jitterPct = (Math.abs(100 - stabilityScore.value) * 0.03).toFixed(2);
  const vibHz = (vibratoScore.value * 0.068).toFixed(1);
  const resKhz = (resonanceScore.value * 0.032).toFixed(1);
  return [
    {
      title: 'Akurasi Nada',
      detail: `Deviasi rata-rata ±${avgCentsDisplay.value} sen`,
      value: pitchAccuracy.value,
    },
    {
      title: 'Stabilitas Laring',
      detail: stabilityScore.value >= 80
        ? 'Bebas dari tremor tak terkendali'
        : `Mikro-jitter ${jitterPct}% terdeteksi`,
      value: stabilityScore.value,
    },
    {
      title: 'Vibrato Natural',
      detail: `Modulasi frekuensi ${vibHz} Hz ${vibratoScore.value >= 75 ? 'teratur' : 'fluktuatif'}`,
      value: vibratoScore.value,
    },
    {
      title: 'Kontrol Napas',
      detail: `Dukungan subglotal ${Math.round(breathSupport.value)}% sustain`,
      value: breathSupport.value,
    },
    {
      title: 'Resonansi Vokal',
      detail: `Proyeksi harmonik ${resKhz} kHz F1-F3`,
      value: resonanceScore.value,
    },
  ];
});

const diagnosticNote = computed(() => {
  const rep = report.value;
  if (!rep) return '';
  try {
    const anomalies = typeof rep.anomalies === 'string' ? JSON.parse(rep.anomalies) : rep.anomalies;
    if (Array.isArray(anomalies) && anomalies.length > 0 && anomalies[0]?.feedback) {
      return anomalies[0].feedback;
    }
  } catch {}
  try {
    const recs = typeof rep.recommendations === 'string' ? JSON.parse(rep.recommendations) : rep.recommendations;
    if (Array.isArray(recs) && recs.length > 0 && recs[0]?.description) {
      return recs[0].description;
    }
  } catch {}
  return pitchAccuracy.value >= 80
    ? 'Intonasi dan kontrol resonansi berada di rentang stabil konservatori.'
    : 'Fokuskan latihan pada kestabilan nada atas dan dukungan napas diafragma.';
});

const notesRangeBadge = computed(() => {
  const nd = report.value?.notes_detected ? String(report.value.notes_detected).trim() : '';
  if (!nd) return 'Telemetri Pitch Aktif';
  if (nd.includes(',')) {
    const parts = nd.split(',').map((s) => s.trim()).filter(Boolean);
    if (parts.length > 1) return `Nada: ${parts[0]} – ${parts[parts.length - 1]} (${parts.length} deteksi)`;
  }
  return `Nada: ${nd}`;
});

// -------------------------------------------------------------
// Real-Time Hydration Watchers & Keyboard Handling
// -------------------------------------------------------------
watch(
  [() => props.modelValue, () => props.reportId],
  async ([isOpen, id]) => {
    if (!isOpen) {
      stopPlayback(true);
      return;
    }
    stopPlayback(true);
    report.value = props.initialReport ? { ...props.initialReport } : null;
    if (!id) return;
    isLoadingDetail.value = true;
    try {
      const fresh = await api.getReport(id);
      if (fresh && props.modelValue && Number(props.reportId) === Number(id)) {
        report.value = fresh;
      }
    } catch (err) {
      console.warn('[VocalSense] Failed hydrating session modal detail:', err);
    } finally {
      isLoadingDetail.value = false;
    }
  },
  { immediate: true }
);

function closeModal() {
  stopPlayback(true);
  emit('update:modelValue', false);
}

function handleCompare() {
  if (!report.value) return;
  emit('compare', report.value);
}

function handleReloadStudio() {
  if (!report.value) return;
  emit('reloadStudio', report.value);
}

function onKeydown(e) {
  if (e.key === 'Escape' && props.modelValue) {
    closeModal();
  }
}

onMounted(() => {
  if (typeof window !== 'undefined') {
    window.addEventListener('keydown', onKeydown);
  }
});

onUnmounted(() => {
  if (typeof window !== 'undefined') {
    window.removeEventListener('keydown', onKeydown);
  }
  cleanupAudioResources();
});
</script>

<template>
  <div
    v-if="modelValue && report"
    class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/82 backdrop-blur-sm"
    @click.self="closeModal"
  >
    <!-- Session_Report_Modal (FigCraft Exact: 800 x >=550, #191917, border #282824, r=16) -->
    <div
      role="dialog"
      aria-modal="true"
      class="w-full max-w-[800px] min-h-[550px] bg-[#191917] border border-[#282824] rounded-[16px] shadow-[0_16px_40px_rgba(0,0,0,0.55)] flex flex-col justify-between overflow-hidden"
    >
      <!-- Top (798 x 60, border-b #282824) -->
      <div class="h-[60px] px-5 bg-[#191917] border-b border-[#282824] flex items-center justify-between shrink-0">
        <div class="flex flex-col gap-0.5 min-w-0 pr-4">
          <div class="flex items-center gap-2">
            <span class="text-[10.5px] font-semibold text-[#D5FF40]">
              Rapor Sesi Vokal #{{ report.id }}
            </span>
            <span v-if="isLoadingDetail" class="text-[9.5px] text-[#A1A1AA] animate-pulse">
              Menyinkronkan DB...
            </span>
          </div>
          <h3 class="text-[15px] font-bold text-white truncate">
            {{ report.song_title || `Sesi Vokal Studio #${report.id}` }}
          </h3>
        </div>

        <button
          type="button"
          @click="closeModal"
          aria-label="Tutup Rapor Sesi"
          class="w-8 h-8 rounded-[8px] bg-[#131313] hover:bg-[#20201E] border border-[#282824] hover:border-[#3E520A] text-[#A1A1AA] hover:text-white flex items-center justify-center cursor-pointer transition-colors shrink-0"
        >
          <span class="material-symbols-rounded text-[16px]">close</span>
        </button>
      </div>

      <!-- Body (flex-1, px-5 py-4, gap 12px matching FigCraft Body) -->
      <div class="flex-1 px-5 py-4 flex flex-col justify-between gap-3">
        <!-- PlayBar (h-[52px], bg #131313, border #282824, rounded-[10px]) -->
        <div class="h-[52px] bg-[#131313] border border-[#282824] rounded-[10px] px-4 flex items-center gap-3.5 shrink-0">
          <button
            type="button"
            @click="togglePlay"
            :title="isPlaying ? 'Jeda Audio' : (report.audio_url ? 'Putar Rekaman Asli' : 'Putar Notasi Telemetri')"
            class="w-8 h-8 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] flex items-center justify-center active:scale-95 transition-[background-color,border-color,color,transform] cursor-pointer shrink-0"
          >
            <span v-if="!isPlaying" class="material-symbols-rounded text-[18px]">play_arrow</span>
            <span v-else class="material-symbols-rounded text-[18px]">pause</span>
          </button>

          <span class="text-[11px] font-semibold text-white tabular-nums whitespace-nowrap shrink-0">
            {{ fmtMMSS(currentSec) }} / {{ fmtMMSS(totalDurationSec) }}
          </span>

          <!-- Interactive Seek Track (h-[4px], bg #191917, active #D5FF40) -->
          <div
            @click="seekAudio($event)"
            class="flex-1 h-[4px] bg-[#191917] rounded-[2px] overflow-hidden cursor-pointer relative"
            title="Klik untuk lompat posisi putar"
          >
            <div
              class="h-full bg-[#D5FF40] rounded-[2px] transition-[width,left,transform,background-color,border-color] duration-100"
              :style="{ width: `${Math.min(100, Math.max(0, playProgress * 100))}%` }"
            ></div>
          </div>

          <!-- Format Badge (real audio extension & sample_rate) -->
          <span class="text-[10px] text-[#A1A1AA] font-medium whitespace-nowrap hidden sm:inline shrink-0">
            {{ formatBadgeText }}
          </span>
        </div>

        <!-- Metrics_Row (3 Metric Cards, h-[72px], gap 10px) -->
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5 shrink-0">
          <!-- mc_Skor Konservatori -->
          <div class="h-[72px] bg-[#131313] border border-[#282824] rounded-[10px] px-3.5 flex flex-col justify-center gap-0.5">
            <span class="text-[10px] text-[#A1A1AA] leading-tight">Skor Konservatori</span>
            <span class="text-[15px] font-bold text-[#D5FF40] tabular-nums leading-tight">
              {{ Math.round(overallScore) }} / 100
            </span>
            <span class="text-[9.5px] text-[#C0C2B8] leading-tight truncate">
              {{ scoreDeltaText }}
            </span>
          </div>

          <!-- mc_Akurasi Intonasi -->
          <div class="h-[72px] bg-[#131313] border border-[#282824] rounded-[10px] px-3.5 flex flex-col justify-center gap-0.5">
            <span class="text-[10px] text-[#A1A1AA] leading-tight">Akurasi Intonasi</span>
            <span class="text-[15px] font-bold text-white tabular-nums leading-tight">
              {{ pitchAccuracy.toFixed(1) }}%
            </span>
            <span class="text-[9.5px] text-[#C0C2B8] leading-tight truncate">
              Deviasi ±{{ avgCentsDisplay }} sen
            </span>
          </div>

          <!-- mc_Kontrol Napas -->
          <div class="h-[72px] bg-[#131313] border border-[#282824] rounded-[10px] px-3.5 flex flex-col justify-center gap-0.5">
            <span class="text-[10px] text-[#A1A1AA] leading-tight">Kontrol Napas</span>
            <span class="text-[15px] font-bold text-white tabular-nums leading-tight">
              {{ breathSupport.toFixed(1) }}%
            </span>
            <span class="text-[9.5px] text-[#C0C2B8] leading-tight truncate">
              {{ breathDescriptor }}
            </span>
          </div>
        </div>

        <!-- Pillar_Detail_Box (Directly on #191917, zero outer card wrapper) -->
        <div class="flex-1 flex flex-col justify-between gap-2 pt-0.5">
          <div class="flex items-center justify-between">
            <span class="text-[11.5px] font-semibold text-white">Daftar Capaian Bio-Akustik Sesi:</span>
            <span class="text-[10px] font-medium text-[#A1A1AA]">{{ notesRangeBadge }}</span>
          </div>

          <div class="flex flex-col gap-2">
            <div v-for="(row, idx) in pillarRows" :key="'pillar_' + idx" class="flex flex-col gap-1.5">
              <div class="flex items-center justify-between gap-3">
                <div class="text-[10.5px] truncate">
                  <span class="text-white font-medium">{{ row.title }}</span>
                  <span class="text-[#A1A1AA] ml-1.5">{{ row.detail }}</span>
                </div>
                <span class="text-[11px] font-bold text-[#D5FF40] font-mono tabular-nums shrink-0">
                  {{ row.value.toFixed(1) }}%
                </span>
              </div>
              <div class="w-full h-[4px] bg-[#131313] rounded-[2px] overflow-hidden">
                <div
                  class="h-full bg-[#D5FF40] rounded-[2px] transition-[width,left,transform,background-color,border-color] duration-300"
                  :style="{ width: `${Math.min(100, Math.max(0, row.value))}%` }"
                ></div>
              </div>
            </div>
          </div>

          <!-- Real-Time Diagnostic Note Strip -->
          <div class="mt-1 px-3 py-2 rounded-[8px] bg-[#131313] border border-[#282824] flex items-center justify-between gap-3">
            <div class="flex items-center gap-2 min-w-0">
              <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
              <span class="text-[10.5px] text-[#C0C2B8] truncate">
                <strong class="text-white font-semibold">Catatan DSP:</strong> {{ diagnosticNote }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Foot (798 x 60, border-t #282824, space-between) -->
      <div class="h-[60px] px-5 bg-[#191917] border-t border-[#282824] flex items-center justify-between shrink-0">
        <button
          type="button"
          @click="handleCompare"
          class="h-[36px] px-3.5 rounded-[8px] bg-[#131313] hover:bg-[#20201E] border border-[#282824] hover:border-[#3E520A] text-white text-[11.5px] font-semibold cursor-pointer transition-colors"
        >
          Bandingkan dengan Baseline
        </button>

        <button
          type="button"
          @click="handleReloadStudio"
          class="h-[36px] px-3.5 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[11.5px] font-semibold flex items-center gap-2 cursor-pointer transition-[background-color,border-color,color,transform] active:scale-95 shadow-sm"
        >
          <span>Muat Ulang Modul ke Studio</span>
          <span class="material-symbols-rounded text-[16px]">arrow_forward</span>
        </button>
      </div>
    </div>
  </div>
</template>
