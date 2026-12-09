<template>
  <div class="rounded-[16px] bg-[#141413] border border-white/[0.08] overflow-hidden">
    <!-- Top Hardware Console Bar -->
    <div class="px-5 py-3 bg-[#191917] border-b border-white/[0.08] flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-3">
        <span
          class="w-2 h-2 rounded-full transition-colors"
          :class="isMicActive ? 'bg-[#D5FF40]' : (activeKeyMidi ? 'bg-[#D5FF40]/80' : 'bg-[#52525B]')"
        ></span>
        <span class="text-xs font-medium text-white">
          {{ isMicActive ? 'Live mic spectrum analyzer' : 'Interactive pitch & FFT sandbox' }}
        </span>
      </div>

      <div class="flex items-center gap-3">
        <span class="hidden sm:inline text-xs text-[#A1A1AA]">
          A4 = <span class="font-mono tabular-nums">440.0</span> Hz
        </span>
        <button
          type="button"
          @click="toggleMic"
          class="h-10 px-4 rounded-[8px] text-xs font-semibold flex items-center gap-2 transition-colors cursor-pointer border focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
          :class="isMicActive
            ? 'bg-[#2A0E0E] border-[#EF4444]/60 text-[#FCA5A5]'
            : 'bg-[#D5FF40] border-[#D5FF40] text-[#0E0E0D] hover:bg-[#c6f030]'"
        >
          <span class="material-symbols-rounded text-[16px]">{{ isMicActive ? 'mic_off' : 'mic' }}</span>
          <span>{{ isMicActive ? 'Matikan Mikrofon' : 'Aktifkan Mikrofon' }}</span>
        </button>
      </div>
    </div>

    <div class="p-5 sm:p-6 flex flex-col gap-5">
      <!-- Mic Error State -->
      <div
        v-if="micError"
        role="alert"
        class="rounded-[8px] bg-[#240A0A] border border-[#EF4444]/40 px-4 py-3 text-xs text-[#FCA5A5]"
      >
        {{ micError }}
      </div>

      <!-- Readout + Canvas Split -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
        <!-- Left 4-col: High-Contrast Precision Readout -->
        <div class="lg:col-span-4 rounded-[12px] bg-[#0E0E0D] border border-white/[0.08] p-5 flex flex-col justify-between gap-4">
          <div class="flex items-baseline justify-between">
            <span class="text-xs text-[#A1A1AA]">Nada aktif</span>
            <span class="text-xs font-medium text-[#D5FF40]">
              {{ isMicActive ? 'Mic input' : 'Synth ref' }}
            </span>
          </div>

          <div class="flex items-baseline gap-2 py-2">
            <span class="text-5xl sm:text-6xl font-semibold tracking-tight text-white leading-none">
              {{ displayNote }}
            </span>
            <span class="text-lg text-[#D5FF40] font-medium" :class="displayFreq > 0 ? 'font-mono tabular-nums' : ''">
              {{ displayFreq > 0 ? `${displayFreq.toFixed(1)} Hz` : 'Siaga' }}
            </span>
          </div>

          <!-- Precision Cents Bar -->
          <div class="flex flex-col gap-2">
            <div class="flex justify-between text-[11px] text-[#A1A1AA]">
              <span class="font-mono tabular-nums">-50¢</span>
              <span :class="[Math.abs(displayCents) <= 15 && displayFreq > 0 ? 'text-[#D5FF40] font-medium' : 'text-[#C4C7BA]', displayFreq > 0 ? 'font-mono tabular-nums' : '']">
                {{ displayFreq > 0 ? `${displayCents > 0 ? '+' : ''}${displayCents} sen` : 'Klik tuts atau nyanyi' }}
              </span>
              <span class="font-mono tabular-nums">+50¢</span>
            </div>
            <div class="h-2.5 rounded-[4px] bg-[#191917] border border-white/[0.08] relative overflow-hidden">
              <div class="absolute left-[34%] right-[34%] top-0 bottom-0 bg-[#D5FF40]/12 border-x border-[#D5FF40]/30"></div>
              <div class="absolute left-1/2 top-0 bottom-0 w-px bg-[#D5FF40]/60"></div>
              <div
                v-if="displayFreq > 0"
                class="absolute top-0 bottom-0 w-2.5 rounded-[2px] bg-[#D5FF40] transition-[left] duration-100"
                :style="{ left: `${50 + (Math.max(-50, Math.min(50, displayCents)) / 50) * 46}%`, transform: 'translateX(-50%)' }"
              ></div>
            </div>
          </div>
        </div>

        <!-- Right 8-col: Real-Time 32-Band FFT Spectrum + Waveform Canvas -->
        <div class="lg:col-span-8 rounded-[12px] bg-[#0E0E0D] border border-white/[0.08] p-3 relative min-h-[212px] flex flex-col">
          <div class="flex items-center justify-between px-2 pb-2 text-[11px] text-[#A1A1AA]">
            <span>Spektrum frekuensi &amp; gelombang audio</span>
            <span>{{ isMicActive ? '48 kHz live' : 'Klik tuts piano di bawah' }}</span>
          </div>
          <div class="flex-1 relative min-h-[168px]">
            <canvas ref="canvasRef" class="w-full h-full block"></canvas>
          </div>
        </div>
      </div>

      <!-- Interactive Playable 1-Octave Piano Keyboard (C4 - C5) -->
      <div class="flex flex-col gap-2">
        <div class="flex items-center justify-between text-xs text-[#A1A1AA]">
          <span>Keyboard referensi (C4 hingga C5): klik tuts untuk mendengar nada murni</span>
          <span class="text-[#C4C7BA]">Web Audio synth</span>
        </div>

        <div class="relative w-full h-[96px] sm:h-[108px] select-none rounded-[8px] overflow-hidden border border-white/[0.08] bg-[#0E0E0D]">
          <!-- White Keys -->
          <div class="grid grid-cols-8 h-full gap-px bg-white/[0.08]">
            <button
              v-for="key in whiteKeys"
              :key="key.midi"
              type="button"
              @mousedown="triggerPianoKey(key)"
              @click="triggerPianoKey(key)"
              class="h-full flex flex-col items-center justify-end pb-2.5 transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[#D5FF40]"
              :class="activeKeyMidi === key.midi
                ? 'bg-[#D5FF40] text-[#0E0E0D]'
                : 'bg-[#191917] hover:bg-[#22221F] text-[#C4C7BA]'"
            >
              <span class="text-xs font-medium">{{ key.label }}</span>
              <span class="text-[10px] opacity-75">{{ key.solfege }}</span>
            </button>
          </div>

          <!-- Black Keys Overlay -->
          <button
            v-for="bKey in blackKeys"
            :key="bKey.midi"
            type="button"
            @mousedown.stop="triggerPianoKey(bKey)"
            @click.stop="triggerPianoKey(bKey)"
            class="absolute top-0 h-[58%] w-[8.5%] -translate-x-1/2 rounded-b-[6px] border border-white/[0.1] flex items-end justify-center pb-1.5 transition-colors cursor-pointer z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            :class="activeKeyMidi === bKey.midi
              ? 'bg-[#D5FF40] text-[#0E0E0D] border-[#D5FF40]'
              : 'bg-[#0E0E0D] hover:bg-[#141413] text-[#A1A1AA]'"
            :style="{ left: `${bKey.leftPct}%` }"
          >
            <span class="text-[10px] font-medium">{{ bKey.label }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue';
import { detectPitch, freqToNote, midiToFreq, playReferenceTone } from '../utils/pitch';

const canvasRef = ref(null);
const isMicActive = ref(false);
const micError = ref('');

const displayNote = ref('A4');
const displayFreq = ref(440.0);
const displayCents = ref(0);
const activeKeyMidi = ref(null);

const whiteKeys = [
  { midi: 60, label: 'C4', solfege: 'Do' },
  { midi: 62, label: 'D4', solfege: 'Re' },
  { midi: 64, label: 'E4', solfege: 'Mi' },
  { midi: 65, label: 'F4', solfege: 'Fa' },
  { midi: 67, label: 'G4', solfege: 'Sol' },
  { midi: 69, label: 'A4', solfege: 'La' },
  { midi: 71, label: 'B4', solfege: 'Si' },
  { midi: 72, label: 'C5', solfege: "Do'" },
];

const blackKeys = [
  { midi: 61, label: 'C#', leftPct: 12.5 },
  { midi: 63, label: 'D#', leftPct: 25.0 },
  { midi: 66, label: 'F#', leftPct: 50.0 },
  { midi: 68, label: 'G#', leftPct: 62.5 },
  { midi: 70, label: 'A#', leftPct: 75.0 },
];

let micStream = null;
let micAudioCtx = null;
let micAnalyser = null;
let rafId = null;
let keyClearTimer = null;
let synthPulse = 0; // Decaying visual amplitude when a piano key is struck
let synthPhase = 0;

function triggerPianoKey(key) {
  if (isMicActive.value) stopMic();
  const freq = midiToFreq(key.midi);
  activeKeyMidi.value = key.midi;
  displayNote.value = key.label.includes('4') || key.label.includes('5') ? key.label : `${key.label}4`;
  displayFreq.value = freq;
  displayCents.value = 0;
  synthPulse = 1.0;

  try {
    playReferenceTone(freq, 0.75, 'triangle');
  } catch {
    // ignore autoplay restriction
  }

  if (keyClearTimer) clearTimeout(keyClearTimer);
  keyClearTimer = setTimeout(() => {
    activeKeyMidi.value = null;
  }, 550);
}

async function toggleMic() {
  if (isMicActive.value) {
    stopMic();
  } else {
    await startMic();
  }
}

async function startMic() {
  micError.value = '';
  try {
    if (!navigator?.mediaDevices?.getUserMedia) {
      micError.value = 'Browser Anda belum mendukung akses mikrofon Web Audio API.';
      return;
    }
    micStream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: false,
        noiseSuppression: false,
        autoGainControl: false,
      },
    });
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    micAudioCtx = new AudioCtx();
    const src = micAudioCtx.createMediaStreamSource(micStream);
    micAnalyser = micAudioCtx.createAnalyser();
    micAnalyser.fftSize = 2048;
    micAnalyser.smoothingTimeConstant = 0.8;
    src.connect(micAnalyser);

    isMicActive.value = true;
    displayNote.value = '--';
    displayFreq.value = 0;
    displayCents.value = 0;
  } catch {
    micError.value = 'Izin mikrofon ditolak atau perangkat input tidak ditemukan.';
    isMicActive.value = false;
  }
}

function stopMic() {
  isMicActive.value = false;
  if (micStream) {
    micStream.getTracks().forEach((t) => t.stop());
    micStream = null;
  }
  if (micAudioCtx && micAudioCtx.state !== 'closed') {
    micAudioCtx.close().catch(() => {});
    micAudioCtx = null;
  }
  micAnalyser = null;
}

function renderLoop() {
  const canvas = canvasRef.value;
  if (canvas) {
    const rect = canvas.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const targetW = Math.round(rect.width * dpr);
      const targetH = Math.round(rect.height * dpr);
      if (canvas.width !== targetW || canvas.height !== targetH) {
        canvas.width = targetW;
        canvas.height = targetH;
      }

      const ctx = canvas.getContext('2d');
      ctx.save();
      ctx.scale(dpr, dpr);
      const W = rect.width;
      const H = rect.height;

      ctx.fillStyle = '#0E0E0D';
      ctx.fillRect(0, 0, W, H);

      // Subtle center reference line
      ctx.strokeStyle = 'rgba(255,255,255,0.06)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, H * 0.5);
      ctx.lineTo(W, H * 0.5);
      ctx.stroke();

      const bars = 32;
      const barGap = 4;
      const barW = Math.max(4, (W - barGap * (bars - 1)) / bars);

      if (isMicActive.value && micAnalyser && micAudioCtx) {
        const freqBins = new Uint8Array(micAnalyser.frequencyBinCount);
        micAnalyser.getByteFrequencyData(freqBins);

        const timeBuf = new Float32Array(micAnalyser.fftSize);
        micAnalyser.getFloatTimeDomainData(timeBuf);

        const detected = detectPitch(timeBuf, micAudioCtx.sampleRate, 0.62);
        if (detected > 0) {
          const info = freqToNote(detected, 440);
          if (info) {
            displayNote.value = `${info.note}${info.octave}`;
            displayFreq.value = info.freq;
            displayCents.value = info.cents;
          }
        }

        // Draw 32-band live FFT bars
        for (let i = 0; i < bars; i++) {
          const binIdx = Math.floor(2 + i * 3.5);
          const val = (freqBins[binIdx] || 0) / 255;
          const bh = Math.max(4, val * (H * 0.78));
          const x = i * (barW + barGap);
          ctx.fillStyle = val > 0.35 ? 'rgba(213, 255, 64, 0.45)' : 'rgba(255, 255, 255, 0.1)';
          ctx.beginPath();
          ctx.roundRect(x, H - bh, barW, bh, 2);
          ctx.fill();
        }

        // Overlay live waveform
        ctx.strokeStyle = '#D5FF40';
        ctx.lineWidth = 2;
        ctx.beginPath();
        const step = Math.floor(timeBuf.length / 180);
        for (let i = 0; i < 180; i++) {
          const x = (i / 179) * W;
          const y = H * 0.5 + timeBuf[i * step] * (H * 0.42);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      } else {
        // Calm idle / synth-responsive spectrum & harmonic wave
        synthPulse = Math.max(0, synthPulse * 0.965);
        synthPhase += 0.04 + synthPulse * 0.12;
        const activeAmp = 0.08 + synthPulse * 0.34;
        const freqRatio = Math.max(1, (displayFreq.value || 440) / 220);

        for (let i = 0; i < bars; i++) {
          const center = Math.min(bars - 3, Math.max(3, Math.round(freqRatio * 6)));
          const dist = Math.abs(i - center);
          const harmonic = Math.exp(-dist * dist * 0.18) * synthPulse;
          const base = 0.06 + harmonic * 0.72;
          const bh = Math.max(4, base * (H * 0.78));
          const x = i * (barW + barGap);
          ctx.fillStyle = harmonic > 0.15 ? 'rgba(213, 255, 64, 0.38)' : 'rgba(255, 255, 255, 0.07)';
          ctx.beginPath();
          ctx.roundRect(x, H - bh, barW, bh, 2);
          ctx.fill();
        }

        ctx.strokeStyle = synthPulse > 0.04 ? '#D5FF40' : 'rgba(213, 255, 64, 0.45)';
        ctx.lineWidth = synthPulse > 0.04 ? 2.25 : 1.5;
        ctx.beginPath();
        for (let x = 0; x <= W; x += 3) {
          const t = (x / W) * Math.PI * 2 * (1.8 + freqRatio * 0.65);
          const env = Math.sin((x / W) * Math.PI);
          const y = H * 0.5 + Math.sin(t + synthPhase) * (H * activeAmp) * env;
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }

      ctx.restore();
    }
  }
  rafId = requestAnimationFrame(renderLoop);
}

onMounted(() => {
  renderLoop();
});

onUnmounted(() => {
  if (rafId) cancelAnimationFrame(rafId);
  if (keyClearTimer) clearTimeout(keyClearTimer);
  stopMic();
});
</script>
