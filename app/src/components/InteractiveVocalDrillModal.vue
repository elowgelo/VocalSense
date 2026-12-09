<template>
  <Teleport to="body">
    <div
      v-if="visible && task"
      class="fixed inset-0 z-[95] bg-black/85 backdrop-blur-sm flex items-center justify-center p-3 sm:p-5 overflow-y-auto font-['Poppins',sans-serif] text-white"
      @click.self="handleClose"
    >
      <div class="w-full max-w-[1160px] rounded-[16px] bg-[#141413] border border-[#282824] p-5 sm:p-6 flex flex-col gap-4 shadow-[0_24px_64px_rgba(0,0,0,0.88)] max-h-[94vh] overflow-y-auto">
        <!-- Header -->
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#282824] pb-3.5">
          <div class="flex flex-col gap-1 min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="px-2.5 py-0.5 rounded-full bg-[#1F2605] border border-[#3E520A] text-[#D5FF40] text-[10px] font-bold">
                Hari ke-{{ task.day }}: {{ blueprint.typeLabel }}
              </span>
              <span class="px-2 py-0.5 rounded-[5px] bg-white/[0.04] border border-white/[0.08] text-[10px] text-[#C0C2B8]">
                {{ blueprint.vowelGuide }}
              </span>
              <span class="text-[10.5px] text-[#A1A1AA]">
                {{ task.duration_minutes }} Menit
              </span>
            </div>
            <h2 class="text-[16px] sm:text-[18px] font-bold text-white tracking-tight truncate">
              {{ task.focus }}
            </h2>
            <p class="text-[11.5px] text-[#A1A1AA] leading-relaxed">
              {{ task.exercise }}
            </p>
          </div>

          <button
            type="button"
            @click="handleClose"
            class="h-9 px-3.5 rounded-[8px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40]/60 text-xs text-[#C0C2B8] hover:text-white flex items-center gap-1.5 self-start sm:self-center shrink-0 cursor-pointer transition-colors"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
            <span>Tutup</span>
          </button>
        </div>

        <!-- Main Visual Grid -->
        <div class="grid grid-cols-1 lg:grid-cols-[1.55fr_1fr] gap-4 items-stretch">
          <!-- LEFT: Live Pitch-Tracking Piano Roll & Transport -->
          <div class="rounded-[14px] bg-[#191917] border border-[#282824] p-4 flex flex-col gap-3.5">
            <!-- Top Live Telemetry Strip -->
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex items-center gap-2.5">
                <div
                  class="px-2.5 py-1 rounded-[7px] border text-[11px] font-semibold flex items-center gap-1.5"
                  :class="isMicActive ? 'bg-[#1F2605] border-[#3E520A] text-[#D5FF40]' : 'bg-[#131313] border-[#282824] text-[#A1A1AA]'"
                >
                  <span
                    class="w-2 h-2 rounded-full"
                    :class="isMicActive ? 'bg-[#D5FF40] animate-pulse' : 'bg-[#71717A]'"
                  ></span>
                  <span>{{ currentTargetNote ? `Target: ${currentTargetNote.note} (${currentTargetNote.solfege})` : `Nada Awal: ${blueprint.notes[0]?.note}` }}</span>
                </div>

                <div class="px-2.5 py-1 rounded-[7px] bg-[#131313] border border-[#282824] text-[11px]">
                  <span class="text-[#8E8E93]">Suara Anda: </span>
                  <span class="font-bold" :class="livePitchColorClass">
                    {{ liveNoteLabel }}
                  </span>
                </div>
              </div>

              <div class="flex items-center gap-2 text-[11px]">
                <span class="text-[#8E8E93]">Akurasi Drill:</span>
                <span
                  class="px-2 py-0.5 rounded-[5px] font-mono tabular-nums font-bold"
                  :class="drillAccuracy >= 75 ? 'bg-[#1F2605] text-[#D5FF40]' : (drillAccuracy > 0 ? 'bg-[#241A08] text-[#FBBF24]' : 'bg-[#131313] text-[#8E8E93]')"
                >
                  {{ totalScoredFrames > 0 ? `${drillAccuracy}%` : '--%' }}
                </span>
              </div>
            </div>

            <!-- Interactive Piano Roll Canvas -->
            <div class="relative w-full h-[260px] sm:h-[290px] rounded-[10px] bg-[#0E0E0D] border border-[#282824] overflow-hidden">
              <canvas ref="canvasRef" class="w-full h-full block"></canvas>

              <!-- Active Syllable / Vowel Floating Pill -->
              <div
                v-if="isRunning && currentTargetNote"
                class="absolute top-2.5 right-3 px-3 py-1 rounded-full bg-[#141413]/90 border border-[#D5FF40]/60 text-[11px] font-bold text-[#D5FF40] shadow-md flex items-center gap-1.5"
              >
                <span class="material-symbols-rounded text-[14px]">graphic_eq</span>
                <span>{{ currentTargetNote.vowel }} ({{ currentTargetNote.note }})</span>
              </div>

              <!-- Mic Error Notice -->
              <div
                v-if="micError"
                class="absolute bottom-2.5 left-3 right-3 rounded-[8px] bg-[#2A0E0E]/95 border border-[#EF4444]/60 px-3 py-2 text-[11px] text-[#FCA5A5]"
              >
                {{ micError }}
              </div>
            </div>

            <!-- Live Cents Deviation Bar -->
            <div class="rounded-[10px] bg-[#131313] border border-[#282824] px-3.5 py-2.5 flex flex-col gap-1.5">
              <div class="flex items-center justify-between text-[10.5px]">
                <span class="text-[#8E8E93]"><span class="font-mono tabular-nums">-50¢</span> (Flat)</span>
                <span :class="livePitchColorClass" class="font-semibold">
                  {{ liveCentsLabel }}
                </span>
                <span class="text-[#8E8E93]"><span class="font-mono tabular-nums">+50¢</span> (Sharp)</span>
              </div>
              <div class="relative h-2.5 rounded-full bg-[#1F1F1D] overflow-hidden">
                <!-- Sweet Spot Center Zone (±20 cents) -->
                <div class="absolute top-0 bottom-0 left-[30%] right-[30%] bg-[#D5FF40]/15 border-x border-[#D5FF40]/40"></div>
                <div class="absolute top-0 bottom-0 left-1/2 w-[2px] -translate-x-1/2 bg-[#D5FF40]/70"></div>
                <!-- Live Pitch Needle -->
                <div
                  v-if="liveDetectedFreq > 0 && currentTargetNote"
                  class="absolute top-0 bottom-0 w-3 -translate-x-1/2 rounded-full transition-[width,left,transform,background-color,border-color] duration-75"
                  :class="Math.abs(liveCentsDiff) <= 25 ?'bg-[#D5FF40]': (Math.abs(liveCentsDiff) <= 45 ?'bg-[#FBBF24]':'bg-[#EF4444]')"
                  :style="{ left: `${centsBarPercent}%` }"
                ></div>
              </div>
            </div>

            <!-- Controls Row: Play Guide / Start Mic / Tempo / Transpose -->
            <div class="flex flex-wrap items-center justify-between gap-2.5 pt-1">
              <div class="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  @click="toggleGuideOnly"
                  class="h-10 px-4 rounded-[8px] text-xs font-semibold flex items-center gap-1.5 transition-colors cursor-pointer"
                  :class="isRunning && !isMicActive
                    ? 'bg-[#241A08] border border-[#D97706] text-[#FBBF24]'
                    : 'bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/70 text-white'"
                >
                  <span class="material-symbols-rounded text-[18px]">{{ isRunning && !isMicActive ? 'stop' : 'volume_up' }}</span>
                  <span>{{ isRunning && !isMicActive ? 'Hentikan Contoh' : 'Dengar Contoh Nada' }}</span>
                </button>

                <button
                  type="button"
                  @click="toggleMicDrill"
                  class="h-10 px-4 rounded-[8px] text-xs font-bold flex items-center gap-1.5 transition-colors cursor-pointer shadow-sm"
                  :class="isRunning && isMicActive
                    ? 'bg-[#EF4444] hover:bg-[#dc2626] text-white'
                    : 'bg-[#D5FF40] hover:bg-[#c8f230] text-[#191917]'"
                >
                  <span class="material-symbols-rounded text-[18px]">{{ isRunning && isMicActive ? 'stop_circle' : 'mic' }}</span>
                  <span>{{ isRunning && isMicActive ? 'Berhenti Latihan' : 'Mulai Latihan + Mic' }}</span>
                </button>
              </div>

              <!-- Tempo & Key Adjust -->
              <div class="flex items-center gap-3 flex-wrap">
                <label class="flex items-center gap-1.5 text-[11px] text-[#A1A1AA]">
                  <span>BPM <span class="font-mono tabular-nums text-white">{{ bpm }}</span></span>
                  <input
                    v-model.number="bpm"
                    type="range"
                    min="55"
                    max="110"
                    step="1"
                    class="w-20 accent-[#D5FF40] cursor-pointer"
                  />
                </label>

                <div class="flex items-center gap-1 bg-[#131313] border border-[#282824] rounded-[7px] px-1.5 py-1 text-[10.5px]">
                  <button
                    type="button"
                    @click="adjustTranspose(-1)"
                    class="w-5 h-5 rounded hover:bg-white/10 text-white font-bold cursor-pointer"
                    title="Turunkan 1 semitone"
                  >−</button>
                  <span class="px-1 text-[#D5FF40] min-w-[46px] text-center tabular-nums">
                    {{ transpose === 0 ? 'Kunci 0' : (transpose > 0 ? `+${transpose} st` : `${transpose} st`) }}
                  </span>
                  <button
                    type="button"
                    @click="adjustTranspose(1)"
                    class="w-5 h-5 rounded hover:bg-white/10 text-white font-bold cursor-pointer"
                    title="Naikkan 1 semitone"
                  >+</button>
                </div>

                <label class="flex items-center gap-1.5 text-[11px] text-[#C0C2B8] cursor-pointer select-none">
                  <input v-model="playSynthWithMic" type="checkbox" class="accent-[#D5FF40]" />
                  <span>Synth</span>
                </label>
              </div>
            </div>
          </div>

          <!-- RIGHT: Visual Technique Guide (Resonance Anatomy + Breathing Pacer + Checklist) -->
          <div class="flex flex-col gap-3.5">
            <!-- Top Row: Resonance Placement SVG + Breathing Pacer -->
            <div class="grid grid-cols-2 gap-3">
              <!-- Resonance Zone Anatomy SVG -->
              <div class="rounded-[14px] bg-[#191917] border border-[#282824] p-3.5 flex flex-col items-center justify-between gap-2">
                <div class="w-full flex items-center justify-between">
                  <span class="text-[10.5px] font-semibold text-white">Zona Resonansi</span>
                  <span class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-[#1F2605] text-[#D5FF40]">
                    {{ resonanceZoneLabel }}
                  </span>
                </div>

                <!-- Stylized Vocal Tract SVG -->
                <svg viewBox="0 0 120 130" class="w-[104px] h-[112px]">
                  <!-- Silhouette head & torso -->
                  <path
                    d="M60 12 C42 12 32 25 32 42 C32 54 37 62 43 68 L43 82 C30 86 20 96 18 118 L102 118 C100 96 90 86 77 82 L77 68 C83 62 88 54 88 42 C88 25 78 12 60 12 Z"
                    fill="#131313"
                    stroke="#32322D"
                    stroke-width="2"
                  />
                  <!-- Head Voice Zone (1000-3000 Hz) -->
                  <ellipse
                    cx="60"
                    cy="29"
                    rx="18"
                    ry="10"
                    :fill="blueprint.resonanceZone === 'head' ? 'rgba(213,255,64,0.32)' : 'rgba(255,255,255,0.04)'"
                    :stroke="blueprint.resonanceZone === 'head' ? '#D5FF40' : '#3F3F3E'"
                    :stroke-width="blueprint.resonanceZone === 'head' ? 2 : 1"
                  />
                  <text x="60" y="32" text-anchor="middle" font-size="7" font-weight="600" :fill="blueprint.resonanceZone === 'head' ? '#D5FF40' : '#71717A'">Head</text>

                  <!-- Mask / Pharyngeal Zone (300-1000 Hz) -->
                  <ellipse
                    cx="60"
                    cy="52"
                    rx="16"
                    ry="9"
                    :fill="blueprint.resonanceZone === 'mask' ? 'rgba(213,255,64,0.32)' : 'rgba(255,255,255,0.04)'"
                    :stroke="blueprint.resonanceZone === 'mask' ? '#D5FF40' : '#3F3F3E'"
                    :stroke-width="blueprint.resonanceZone === 'mask' ? 2 : 1"
                  />
                  <text x="60" y="55" text-anchor="middle" font-size="7" font-weight="600" :fill="blueprint.resonanceZone === 'mask' ? '#D5FF40' : '#71717A'">Mask</text>

                  <!-- Chest / Diaphragm Zone (100-300 Hz) -->
                  <ellipse
                    cx="60"
                    cy="99"
                    rx="24"
                    ry="13"
                    :fill="blueprint.resonanceZone === 'chest' ? 'rgba(213,255,64,0.32)' : 'rgba(255,255,255,0.04)'"
                    :stroke="blueprint.resonanceZone === 'chest' ? '#D5FF40' : '#3F3F3E'"
                    :stroke-width="blueprint.resonanceZone === 'chest' ? 2 : 1"
                  />
                  <text x="60" y="102" text-anchor="middle" font-size="7" font-weight="600" :fill="blueprint.resonanceZone === 'chest' ? '#D5FF40' : '#71717A'">Chest</text>
                </svg>

                <span class="text-[10px] text-[#A1A1AA] text-center">
                  {{ resonanceFreqHint }}
                </span>
              </div>

              <!-- Animated Breathing Pacer -->
              <div class="rounded-[14px] bg-[#191917] border border-[#282824] p-3.5 flex flex-col items-center justify-between gap-2">
                <div class="w-full flex items-center justify-between">
                  <span class="text-[10.5px] font-semibold text-white">Pacer Napas</span>
                  <button
                    type="button"
                    @click="toggleBreathPacer"
                    class="text-[10px] font-semibold px-2 py-0.5 rounded bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[#D5FF40] cursor-pointer"
                  >
                    {{ breathRunning ? 'Stop' : 'Mulai' }}
                  </button>
                </div>

                <div class="relative w-[104px] h-[104px] flex items-center justify-center">
                  <div
                    class="rounded-full bg-[#D5FF40]/15 border-2 border-[#D5FF40] flex items-center justify-center transition-[width,left,transform,background-color,border-color] duration-700 ease-in-out"
                    :style="{ width: `${breathCirclePx}px`, height: `${breathCirclePx}px` }"
                  >
                    <div class="text-center">
                      <div class="text-[11px] font-bold text-[#D5FF40]">{{ breathPhaseLabel }}</div>
                      <div class="text-[13px] font-mono font-bold text-white">{{ breathSecondsLeft }}s</div>
                    </div>
                  </div>
                </div>

                <span class="text-[10px] text-[#A1A1AA] text-center">
                  <span class="font-mono tabular-nums">{{ blueprint.breathCycle.inhale }}s</span> tarik, <span class="font-mono tabular-nums">{{ blueprint.breathCycle.hold }}s</span> tahan, <span class="font-mono tabular-nums">{{ blueprint.breathCycle.exhale }}s</span> suara
                </span>
              </div>
            </div>

            <!-- Technique Step Checklist -->
            <div class="rounded-[14px] bg-[#191917] border border-[#282824] p-4 flex flex-col gap-2.5 flex-1">
              <div class="text-xs font-semibold text-white flex items-center gap-1.5">
                <span class="material-symbols-rounded text-[16px] text-[#D5FF40]">psychology</span>
                <span>Panduan Teknik Visual</span>
              </div>

              <div
                v-for="(tip, idx) in blueprint.tips"
                :key="idx"
                class="rounded-[9px] bg-[#131313] border border-[#282824] px-3 py-2.5 flex items-start gap-2.5"
              >
                <span class="w-5 h-5 rounded-full bg-[#1F2605] border border-[#3E520A] text-[#D5FF40] text-[10px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                  {{ idx + 1 }}
                </span>
                <div>
                  <div class="text-[11.5px] font-semibold text-white">{{ tip.label }}</div>
                  <div class="text-[10.5px] text-[#A1A1AA] leading-relaxed mt-0.5">{{ tip.text }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Footer CTA -->
        <div class="flex flex-wrap items-center justify-between gap-3 border-t border-[#282824] pt-3">
          <div class="text-[11px] text-[#A1A1AA]">
            Tips: Klik <strong class="text-white">Dengar Contoh Nada</strong> dulu untuk menghafal melodi, lalu aktifkan <strong class="text-[#D5FF40]">Mulai Latihan + Mic</strong>.
          </div>

          <div class="flex items-center gap-2.5">
            <button
              type="button"
              @click="goToStudio"
              class="h-9 px-3.5 rounded-[8px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40]/60 text-xs font-medium text-white cursor-pointer"
            >
              Rekam Evaluasi di Studio
            </button>
            <button
              v-if="task.status !== 'completed'"
              type="button"
              :disabled="completing"
              @click="emit('complete', task.day)"
              class="h-9 px-4 rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] disabled:opacity-50 text-[#191917] text-xs font-bold cursor-pointer"
            >
              {{ completing ? 'Menyimpan...' : `Tandai Hari ${task.day} Selesai` }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, onUnmounted, nextTick } from 'vue';
import { useRouter } from 'vue-router';
import { detectPitch, freqToNote, midiToFreq, playReferenceTone } from '../utils/pitch';
import { buildDrillBlueprint, midiToNoteLabel } from '../utils/drillBlueprints';

const props = defineProps({
  visible: { type: Boolean, default: false },
  task: { type: Object, default: null },
  profile: { type: Object, default: null },
  completing: { type: Boolean, default: false },
});

const emit = defineEmits(['close', 'complete']);
const router = useRouter();

const canvasRef = ref(null);
const bpm = ref(76);
const transpose = ref(0);
const playSynthWithMic = ref(true);

const isRunning = ref(false);
const isMicActive = ref(false);
const micError = ref('');

// Live pitch state
const currentBeat = ref(0);
const liveDetectedFreq = ref(-1);
const liveNoteLabel = ref('—');
const liveCentsDiff = ref(0);
const onPitchFrames = ref(0);
const totalScoredFrames = ref(0);
const pitchTrail = ref([]); // Array of { beat, midi, centsDiff }

// Breathing pacer state
const breathRunning = ref(false);
const breathPhase = ref('inhale'); // inhale | hold | exhale | rest
const breathSecondsLeft = ref(4);
let breathInterval = null;

// Audio & animation handles
let rafId = null;
let startTimestamp = 0;
let lastTriggeredNoteIdx = -1;
let micStream = null;
let micAudioCtx = null;
let micAnalyser = null;
let micBuffer = null;

const blueprint = computed(() => buildDrillBlueprint(props.task, props.profile, transpose.value));

const currentTargetNote = computed(() => {
  const b = currentBeat.value;
  return blueprint.value.notes.find((n) => b >= n.startBeat && b < n.startBeat + n.beats) || null;
});

const drillAccuracy = computed(() => {
  if (totalScoredFrames.value <= 0) return 0;
  return Math.round((onPitchFrames.value / totalScoredFrames.value) * 100);
});

const livePitchColorClass = computed(() => {
  if (liveDetectedFreq.value <= 0 || !currentTargetNote.value) return 'text-[#A1A1AA]';
  const abs = Math.abs(liveCentsDiff.value);
  if (abs <= 25) return 'text-[#D5FF40]';
  if (abs <= 45) return 'text-[#FBBF24]';
  return 'text-[#EF4444]';
});

const liveCentsLabel = computed(() => {
  if (liveDetectedFreq.value <= 0 || !currentTargetNote.value) {
    return isMicActive.value ? 'Bernyanyilah ke mikrofon...' : '0¢ (Siap)';
  }
  const c = Math.round(liveCentsDiff.value);
  if (Math.abs(c) <= 15) return `${c >= 0 ? '+' : ''}${c}¢ (Tepat Nada)`;
  return c > 0 ? `+${c}¢ (Terlalu Tinggi)` : `${c}¢ (Terlalu Rendah)`;
});

const centsBarPercent = computed(() => {
  const clamped = Math.max(-50, Math.min(50, liveCentsDiff.value));
  return 50 + clamped;
});

const resonanceZoneLabel = computed(() => {
  if (blueprint.value.resonanceZone === 'head') return 'Head Voice';
  if (blueprint.value.resonanceZone === 'chest') return 'Chest Voice';
  return 'Mask / Mix';
});

const resonanceFreqHint = computed(() => {
  if (blueprint.value.resonanceZone === 'head') return 'Fokus getaran 1000–3000 Hz (ringan & jernih)';
  if (blueprint.value.resonanceZone === 'chest') return 'Fokus getaran 100–300 Hz (hangat & stabil)';
  return 'Fokus getaran 300–1000 Hz (proyeksi tulang pipi)';
});

const breathPhaseLabel = computed(() => {
  if (!breathRunning.value) return 'Siap';
  if (breathPhase.value === 'inhale') return 'Tarik';
  if (breathPhase.value === 'hold') return 'Tahan';
  if (breathPhase.value === 'exhale') return 'Suara';
  return 'Rileks';
});

const breathCirclePx = computed(() => {
  if (!breathRunning.value) return 68;
  if (breathPhase.value === 'inhale') return 98;
  if (breathPhase.value === 'hold') return 98;
  if (breathPhase.value === 'exhale') return 62;
  return 68;
});

function adjustTranspose(delta) {
  transpose.value = Math.max(-5, Math.min(5, transpose.value + delta));
  drawCanvas();
}

function stopBreathPacer() {
  if (breathInterval) {
    clearInterval(breathInterval);
    breathInterval = null;
  }
  breathRunning.value = false;
  breathPhase.value = 'inhale';
  breathSecondsLeft.value = blueprint.value.breathCycle.inhale;
}

function toggleBreathPacer() {
  if (breathRunning.value) {
    stopBreathPacer();
    return;
  }
  const c = blueprint.value.breathCycle;
  const order = [
    { key: 'inhale', dur: c.inhale },
    { key: 'hold', dur: c.hold },
    { key: 'exhale', dur: c.exhale },
    { key: 'rest', dur: c.rest },
  ];
  let idx = 0;
  breathRunning.value = true;
  breathPhase.value = order[0].key;
  breathSecondsLeft.value = order[0].dur;

  breathInterval = setInterval(() => {
    breathSecondsLeft.value -= 1;
    if (breathSecondsLeft.value <= 0) {
      idx = (idx + 1) % order.length;
      breathPhase.value = order[idx].key;
      breathSecondsLeft.value = order[idx].dur;
    }
  }, 1000);
}

function stopAudioAndLoop() {
  if (rafId) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
  if (micStream) {
    micStream.getTracks().forEach((t) => t.stop());
    micStream = null;
  }
  if (micAudioCtx) {
    try {
      micAudioCtx.close();
    } catch {}
    micAudioCtx = null;
  }
  micAnalyser = null;
  micBuffer = null;
  isRunning.value = false;
  isMicActive.value = false;
  lastTriggeredNoteIdx = -1;
}

async function startSession(withMic) {
  stopAudioAndLoop();
  micError.value = '';
  pitchTrail.value = [];
  onPitchFrames.value = 0;
  totalScoredFrames.value = 0;
  liveDetectedFreq.value = -1;
  liveNoteLabel.value = '—';
  liveCentsDiff.value = 0;
  currentBeat.value = 0;
  lastTriggeredNoteIdx = -1;

  if (withMic) {
    try {
      micStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
        },
      });
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      micAudioCtx = new AudioCtx();
      const source = micAudioCtx.createMediaStreamSource(micStream);
      micAnalyser = micAudioCtx.createAnalyser();
      micAnalyser.fftSize = 2048;
      source.connect(micAnalyser);
      micBuffer = new Float32Array(micAnalyser.fftSize);
      isMicActive.value = true;
    } catch (err) {
      micError.value = 'Mikrofon tidak dapat diakses. Izinkan akses mikrofon browser untuk panduan pitch live.';
      stopAudioAndLoop();
      return;
    }
  }

  isRunning.value = true;
  startTimestamp = performance.now();
  tickFrame();
}

function toggleGuideOnly() {
  if (isRunning.value && !isMicActive.value) {
    stopAudioAndLoop();
    drawCanvas();
    return;
  }
  startSession(false);
}

function toggleMicDrill() {
  if (isRunning.value && isMicActive.value) {
    stopAudioAndLoop();
    drawCanvas();
    return;
  }
  startSession(true);
}

function tickFrame() {
  if (!isRunning.value) return;

  const bp = blueprint.value;
  const elapsedSec = (performance.now() - startTimestamp) / 1000;
  const beatsPerSec = bpm.value / 60;
  const beatNow = elapsedSec * beatsPerSec;

  if (beatNow >= bp.totalBeats) {
    // Loop seamlessly so user can repeat smoothly
    startTimestamp = performance.now();
    currentBeat.value = 0;
    lastTriggeredNoteIdx = -1;
    pitchTrail.value = [];
  } else {
    currentBeat.value = beatNow;
  }

  // Trigger reference synth when entering a new note block
  const target = currentTargetNote.value;
  if (target && target.index !== lastTriggeredNoteIdx) {
    lastTriggeredNoteIdx = target.index;
    if (!isMicActive.value || playSynthWithMic.value) {
      const noteSec = Math.max(0.25, (target.beats / beatsPerSec) * 0.92);
      playReferenceTone(midiToFreq(target.midi), noteSec, 'triangle');
    }
  }

  // Sample live mic pitch
  if (isMicActive.value && micAnalyser && micBuffer && micAudioCtx) {
    micAnalyser.getFloatTimeDomainData(micBuffer);
    const freq = detectPitch(micBuffer, micAudioCtx.sampleRate, 0.62);
    if (freq > 0) {
      liveDetectedFreq.value = freq;
      const info = freqToNote(freq);
      if (info) {
        liveNoteLabel.value = `${info.note}${info.octave}`;
      }
      const rawMidi = 12 * Math.log2(freq / 440) + 69;
      if (target) {
        const diffCents = (rawMidi - target.midi) * 100;
        liveCentsDiff.value = diffCents;
        totalScoredFrames.value += 1;
        if (Math.abs(diffCents) <= 30) {
          onPitchFrames.value += 1;
        }
        pitchTrail.value.push({
          beat: currentBeat.value,
          midi: rawMidi,
          centsDiff: diffCents,
        });
        if (pitchTrail.value.length > 600) {
          pitchTrail.value.shift();
        }
      }
    } else {
      liveDetectedFreq.value = -1;
      liveNoteLabel.value = '—';
    }
  }

  drawCanvas();
  rafId = requestAnimationFrame(tickFrame);
}

function drawCanvas() {
  const canvas = canvasRef.value;
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  if (!rect.width || !rect.height) return;

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  if (canvas.width !== Math.round(rect.width * dpr) || canvas.height !== Math.round(rect.height * dpr)) {
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
  }

  const ctx = canvas.getContext('2d');
  ctx.save();
  ctx.scale(dpr, dpr);

  const W = rect.width;
  const H = rect.height;
  const leftPad = 48;
  const rightPad = 14;
  const topPad = 18;
  const bottomPad = 24;
  const plotW = W - leftPad - rightPad;
  const plotH = H - topPad - bottomPad;

  const bp = blueprint.value;
  const midiSpan = Math.max(6, bp.maxMidi - bp.minMidi);

  const midiToY = (midi) => topPad + ((bp.maxMidi - midi) / midiSpan) * plotH;
  const beatToX = (beat) => leftPad + (beat / bp.totalBeats) * plotW;

  // Background
  ctx.fillStyle = '#0E0E0D';
  ctx.fillRect(0, 0, W, H);

  // Horizontal semitone grid + left piano rail labels
  ctx.font = '10px "Poppins", sans-serif';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';

  for (let m = bp.minMidi; m <= bp.maxMidi; m++) {
    const y = midiToY(m);
    const label = midiToNoteLabel(m);
    const isNatural = !label.includes('#');
    ctx.strokeStyle = isNatural ? 'rgba(255,255,255,0.06)' : 'rgba(255,255,255,0.025)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(leftPad, y);
    ctx.lineTo(W - rightPad, y);
    ctx.stroke();

    if (isNatural) {
      ctx.fillStyle = '#71717A';
      ctx.fillText(label, leftPad - 8, y);
    }
  }

  // Left rail divider
  ctx.strokeStyle = 'rgba(255,255,255,0.08)';
  ctx.beginPath();
  ctx.moveTo(leftPad, 0);
  ctx.lineTo(leftPad, H);
  ctx.stroke();

  // Target note blocks
  const rowH = Math.max(18, Math.min(28, plotH / midiSpan * 1.15));
  for (const n of bp.notes) {
    const x1 = beatToX(n.startBeat) + 2;
    const x2 = beatToX(n.startBeat + n.beats) - 2;
    const w = Math.max(12, x2 - x1);
    const cy = midiToY(n.midi);
    const y = cy - rowH / 2;
    const isActive = isRunning.value && currentBeat.value >= n.startBeat && currentBeat.value < n.startBeat + n.beats;

    ctx.fillStyle = isActive ? 'rgba(213, 255, 64, 0.28)' : 'rgba(213, 255, 64, 0.11)';
    ctx.strokeStyle = isActive ? '#D5FF40' : 'rgba(213, 255, 64, 0.45)';
    ctx.lineWidth = isActive ? 2 : 1;

    ctx.beginPath();
    ctx.roundRect(x1, y, w, rowH, 5);
    ctx.fill();
    ctx.stroke();

    // Vibrato sine corridor overlay if vibrato drill
    if (bp.type === 'vibrato_control' && n.vowel === 'Vibrato') {
      ctx.strokeStyle = 'rgba(213, 255, 64, 0.75)';
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      for (let px = 0; px <= w; px += 2) {
        const waveY = cy + Math.sin((px / w) * Math.PI * 10) * (rowH * 0.28);
        if (px === 0) ctx.moveTo(x1 + px, waveY);
        else ctx.lineTo(x1 + px, waveY);
      }
      ctx.stroke();
    }

    // Note + Solfege label inside block
    ctx.fillStyle = isActive ? '#FFFFFF' : '#D5FF40';
    ctx.font = 'bold 10px "Poppins", sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${n.solfege} (${n.note})`, x1 + w / 2, cy);
  }

  // Live user pitch trail
  if (pitchTrail.value.length > 1) {
    for (let i = 1; i < pitchTrail.value.length; i++) {
      const prev = pitchTrail.value[i - 1];
      const curr = pitchTrail.value[i];
      if (curr.beat - prev.beat > 0.6) continue;
      const x1 = beatToX(prev.beat);
      const y1 = midiToY(prev.midi);
      const x2 = beatToX(curr.beat);
      const y2 = midiToY(curr.midi);
      const absC = Math.abs(curr.centsDiff);
      ctx.strokeStyle = absC <= 25 ? '#D5FF40' : (absC <= 45 ? '#FBBF24' : '#EF4444');
      ctx.lineWidth = 3;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
    }
  }

  // Playhead line
  if (isRunning.value) {
    const px = beatToX(currentBeat.value);
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(px, topPad - 6);
    ctx.lineTo(px, H - bottomPad + 6);
    ctx.stroke();

    // Glowing head dot
    ctx.fillStyle = '#D5FF40';
    ctx.beginPath();
    ctx.arc(px, topPad - 6, 4, 0, Math.PI * 2);
    ctx.fill();
  }

  // Bottom beat labels
  ctx.fillStyle = '#71717A';
  ctx.font = '9.5px "Poppins", sans-serif';
  ctx.textAlign = 'center';
  for (const n of bp.notes) {
    const cx = beatToX(n.startBeat + n.beats / 2);
    ctx.fillText(n.vowel, cx, H - 9);
  }

  ctx.restore();
}

function handleClose() {
  stopAudioAndLoop();
  stopBreathPacer();
  emit('close');
}

function goToStudio() {
  handleClose();
  router.push('/studio');
}

watch(
  () => [props.visible, props.task],
  async ([vis]) => {
    if (!vis) {
      stopAudioAndLoop();
      stopBreathPacer();
      return;
    }
    transpose.value = 0;
    bpm.value = blueprint.value.defaultBpm;
    breathSecondsLeft.value = blueprint.value.breathCycle.inhale;
    await nextTick();
    drawCanvas();
  },
  { immediate: true }
);

onUnmounted(() => {
  stopAudioAndLoop();
  stopBreathPacer();
});
</script>
