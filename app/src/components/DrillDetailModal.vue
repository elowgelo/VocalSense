<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { getStoredUser } from '../api/client';
import { playReferenceTone } from '../utils/pitch';

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  drill: {
    type: Object,
    default: null,
  },
  systemConfig: {
    type: Object,
    default: null,
  },
  userSummary: {
    type: Object,
    default: null,
  },
  showBackToCatalog: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(['update:modelValue', 'back-to-catalog', 'start-drill']);

const detectedMicLabel = ref(getStoredUser()?.calibratedHardware || 'Mikrofon Default Sistem');
const sampleRateKhz = ref('48.0');
const isPreviewPlaying = ref(false);
let previewTimers = [];

const pitchTolerance = computed(() => {
  const val = Number(props.systemConfig?.pitch_tolerance_cents);
  return Number.isFinite(val) ? Math.round(val) : 20;
});

const drillNotes = computed(() => {
  if (!props.drill?.notes || !Array.isArray(props.drill.notes)) return [];
  return props.drill.notes;
});

const rangeHeaderText = computed(() => {
  if (!props.drill) return '';
  if (props.drill.range_detail) return props.drill.range_detail;
  const r = props.drill.range || 'C4 - C5';
  return r.includes('Oktaf') ? r : `${r} (1 Oktaf)`;
});

function clearPreviewTimers() {
  previewTimers.forEach((id) => clearTimeout(id));
  previewTimers = [];
  isPreviewPlaying.value = false;
}

function togglePreviewSequence() {
  if (isPreviewPlaying.value) {
    clearPreviewTimers();
    return;
  }
  const notes = drillNotes.value;
  if (notes.length === 0) return;

  clearPreviewTimers();
  isPreviewPlaying.value = true;

  let delayMs = 0;
  notes.forEach((n) => {
    const durSec = Number(n.duration) || 0.8;
    const tid = setTimeout(() => {
      playReferenceTone(n.freq, durSec, 'triangle');
    }, delayMs);
    previewTimers.push(tid);
    delayMs += Math.round(durSec * 1000) + 160;
  });

  const endTid = setTimeout(() => {
    clearPreviewTimers();
  }, delayMs + 80);
  previewTimers.push(endTid);
}

async function detectAudioHardware() {
  const cached = getStoredUser();
  if (cached?.calibratedHardware) {
    detectedMicLabel.value = cached.calibratedHardware;
  }
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (AudioCtx) {
      const ctx = new AudioCtx();
      if (ctx.sampleRate) {
        sampleRateKhz.value = (ctx.sampleRate / 1000).toFixed(1);
      }
      ctx.close().catch(() => {});
    }
  } catch {}

  try {
    if (navigator.mediaDevices?.enumerateDevices) {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const inputs = devices.filter((d) => d.kind === 'audioinput');
      const named = inputs.find((d) => d.label && d.label.trim().length > 0);
      if (named) {
        detectedMicLabel.value = named.label.trim();
      } else if (inputs.length > 0 && !cached?.calibratedHardware) {
        detectedMicLabel.value = `Mikrofon Sistem (${inputs.length} input terdeteksi)`;
      }
    }
  } catch {}
}

function closeModal() {
  clearPreviewTimers();
  emit('update:modelValue', false);
}

function handleStart() {
  if (!props.drill) return;
  clearPreviewTimers();
  emit('start-drill', props.drill);
}

function handleKeydown(e) {
  if (e.key === 'Escape' && props.modelValue) {
    closeModal();
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      detectAudioHardware();
    } else {
      clearPreviewTimers();
    }
  },
  { immediate: true }
);

onMounted(() => {
  window.addEventListener('keydown', handleKeydown);
});

onUnmounted(() => {
  clearPreviewTimers();
  window.removeEventListener('keydown', handleKeydown);
});
</script>

<template>
  <div
    v-if="modelValue && drill"
    data-testid="drill-detail-modal"
    class="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/82 backdrop-blur-[2px]"
    @click.self="closeModal"
  >
    <!-- Screen_08_Detail_Latihan_Modal: FigCraft Floating_Drill_Modal_Card (840x750) -->
    <div
      data-testid="drill-detail-card"
      class="w-[840px] max-w-[calc(100vw-32px)] h-[750px] max-h-[calc(100vh-32px)] rounded-[12px] border-[1.5px] border-[#D5FF40] pt-[28px] px-[32px] pb-[24px] shadow-[0_16px_40px_rgba(0,0,0,0.55)] flex flex-col justify-between gap-[18px] font-['Poppins',sans-serif] overflow-hidden select-none"
      style="background: linear-gradient(135deg, #161614 0%, #21211F 100%);"
    >
      <!-- Top Content -->
      <div class="flex flex-col gap-[18px] min-h-0">
        <!-- M_Hdr (32px) -->
        <div class="h-[32px] flex items-center justify-between gap-3 shrink-0">
          <div class="flex items-center gap-2 text-[#D5FF40] text-[11px] font-semibold truncate">
            <span>Tingkat {{ drill.level || 'Pemula' }}</span>
            <span class="text-[#8E8E93] font-normal">({{ drill.category || 'Arpeggio Pentatonik' }})</span>
          </div>
          <button
            type="button"
            data-testid="drill-close-x"
            @click="closeModal"
            class="w-[32px] h-[32px] rounded-[6px] bg-[#191917] border border-[#282824] hover:border-[#3E520A] text-[#D4D4D8] hover:text-white flex items-center justify-center cursor-pointer transition-colors shrink-0"
            title="Tutup Modal"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>

        <!-- Title -->
        <h2 class="text-[22px] font-semibold text-white tracking-tight leading-[33px]">
          {{ drill.title }}
        </h2>

        <!-- Formula -->
        <div class="text-[14px] font-medium text-white leading-[21px] -mt-1">
          {{ drill.formula }}
        </div>

        <!-- Description -->
        <p class="text-[12px] text-[#A1A1AA] leading-[18px]">
          {{ drill.desc }}
        </p>

        <!-- Specs_Row -->
        <div class="flex flex-wrap items-center gap-x-[20px] gap-y-1 text-[11.5px] font-medium text-[#D4D4D8]">
          <span>Jangkauan Vokal: {{ rangeHeaderText }}</span>
          <span>Tempo: <span class="font-mono tabular-nums">{{ drill.tempo || 76 }}</span> BPM, birama <span class="font-mono tabular-nums">{{ drill.time_signature || '4/4' }}</span></span>
          <span class="text-[#D5FF40]">Sensor Pitch Real-time (toleransi <span class="font-mono tabular-nums">{{ pitchTolerance }}</span>c)</span>
          <span v-if="drill.attempts_count > 0" class="text-[#A1A1AA]"><span class="font-mono tabular-nums">{{ drill.attempts_count }}</span>x dilatih (skor <span class="font-mono tabular-nums">{{ Math.round(drill.best_score) }}</span>)</span>
        </div>

        <!-- Divider -->
        <div class="h-px bg-[#282824] w-full shrink-0"></div>

        <!-- Instr_Sec (3-Phase Listen-Then-Sing) -->
        <div class="flex flex-col gap-[14px]">
          <div class="text-[11px] font-semibold text-[#A1A1AA]">
            Instruksi 3 Tahap Latihan: Dengarkan dan Nyanyikan
          </div>

          <!-- Phase 01 -->
          <div class="flex items-start gap-[14px]">
            <span class="text-[13px] font-mono tabular-nums font-bold text-[#D5FF40] shrink-0 leading-[20px]">01.</span>
            <div class="flex flex-col gap-[2px] flex-1">
              <div class="flex items-center justify-between gap-2">
                <strong class="text-[12.5px] font-semibold text-white leading-[19px]">
                  Fase 1 (Listen): Dengarkan Acuan Nada
                </strong>
                <button
                  type="button"
                  data-testid="drill-preview-btn"
                  @click="togglePreviewSequence"
                  class="text-[11px] font-semibold text-[#D5FF40] hover:underline cursor-pointer bg-transparent border-0 p-0 shrink-0 inline-flex items-center gap-1"
                >
                  <span class="material-symbols-rounded text-[15px]">{{ isPreviewPlaying ? 'stop' : 'play_arrow' }}</span>
                  <span>{{ isPreviewPlaying ? 'Hentikan Nada' : 'Dengarkan Contoh Nada' }}</span>
                </button>
              </div>
              <p class="text-[11px] text-[#A1A1AA] leading-[17px]">
                Dengarkan nada acuan piano synthesizer tanpa bersuara untuk menanamkan referensi frekuensi akurat pada memori auditori Anda.
              </p>
            </div>
          </div>

          <!-- Phase 02 -->
          <div class="flex items-start gap-[14px]">
            <span class="text-[13px] font-mono tabular-nums font-bold text-[#A1A1AA] shrink-0 leading-[20px]">02.</span>
            <div class="flex flex-col gap-[2px]">
              <strong class="text-[12.5px] font-semibold text-[#D4D4D8] leading-[19px]">
                Fase 2 (Sing): Tirukan Vokal Solmisasi
              </strong>
              <p class="text-[11px] text-[#A1A1AA] leading-[17px]">
                Lantunkan vokal mengikuti nada target. Sensor pitch akan melacak intonasi secara real-time.
              </p>
            </div>
          </div>

          <!-- Phase 03 -->
          <div class="flex items-start gap-[14px]">
            <span class="text-[13px] font-mono tabular-nums font-bold text-[#A1A1AA] shrink-0 leading-[20px]">03.</span>
            <div class="flex flex-col gap-[2px]">
              <strong class="text-[12.5px] font-semibold text-[#D4D4D8] leading-[19px]">
                Fase 3 (Evaluate): Evaluasi dan Skor AI
              </strong>
              <p class="text-[11px] text-[#A1A1AA] leading-[17px]">
                AI menganalisis akurasi nada, kestabilan vibrato, dan transisi interval, lalu memberikan skor pedagogis instan beserta rekomendasi latihan.
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- spacer_bot (FigCraft 168px flexible space, zero nested box) -->
      <div class="flex-1 min-h-[16px]"></div>

      <!-- Bottom_Action_Bar (54px) -->
      <div class="h-[54px] pt-[12px] border-t border-[#282824] flex flex-col sm:flex-row sm:items-center justify-between gap-3 shrink-0">
        <div class="flex items-center gap-[8px] text-[11px] text-[#A1A1AA] min-w-0">
          <span class="material-symbols-rounded text-[#A1A1AA] text-[16px] shrink-0">mic</span>
          <span data-testid="drill-mic-status" class="truncate">
            Mikrofon: {{ detectedMicLabel }}, audio synth <span class="font-mono tabular-nums">{{ sampleRateKhz }}</span> kHz siap
          </span>
        </div>

        <button
          type="button"
          data-testid="drill-start-btn"
          @click="handleStart"
          class="h-[42px] px-[24px] rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#0F0F0F] font-bold text-[12.5px] flex items-center justify-center gap-2 cursor-pointer transition-[background-color,border-color,color,transform] active:scale-[0.98] shadow-sm shrink-0 whitespace-nowrap"
        >
          <span>Mulai Latihan Solfeggio</span>
          <span class="material-symbols-rounded text-[16px]">arrow_forward</span>
        </button>
      </div>
    </div>
  </div>
</template>
