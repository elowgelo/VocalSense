<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue';
import { useRouter } from 'vue-router';
import { api, getStoredUser, clearAuth, isAdminUser } from '../api/client';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import InteractiveVocalDrillModal from '../components/InteractiveVocalDrillModal.vue';
import { buildDrillBlueprint } from '../utils/drillBlueprints';

const router = useRouter();

// -------------------------------------------------------------
// Auth & User State
// -------------------------------------------------------------
const isNavOpen = ref(false);
const storedUser = ref(getStoredUser());
const isLoggedIn = computed(() => !!storedUser.value);
const isAdmin = computed(() => isAdminUser(storedUser.value));
watch(isNavOpen, (open) => {
  if (open) storedUser.value = getStoredUser();
});
const currentUserName = computed(() => storedUser.value?.name || 'Vokalis VocalSense');
const currentUserTier = computed(() => {
  const tier = storedUser.value?.tier || 'Pro';
  return tier.charAt(0).toUpperCase() + tier.slice(1) + ' Tier';
});
const currentUserInitials = computed(() => {
  if (!storedUser.value?.name) return 'VS';
  const parts = storedUser.value.name.trim().split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return storedUser.value.name.slice(0, 2).toUpperCase();
});

async function handleLogout() {
  try {
    await api.logout();
  } catch {}
  clearAuth();
  storedUser.value = null;
  isNavOpen.value = false;
  router.push('/login');
}

// -------------------------------------------------------------
// Realtime Reports, AI Practice Plan & Execution State
// -------------------------------------------------------------
const isLoading = ref(true);
const isGenerating = ref(false);
const isResetting = ref(false);
const isChatLoading = ref(false);

const userReports = ref([]);
const activePlan = ref(null);
const userProfile = ref(null);
const isPlanLocked = ref(false);
const isFreeUser = computed(() => {
  const t = storedUser.value?.tier;
  return (!t || t.toLowerCase() === 'free') && !isAdmin.value;
});

const formattedTodayDate = computed(() => {
  return new Date().toLocaleDateString('id-ID', {
    day: 'numeric',
    month: 'long',
    year: 'numeric'
  });
});

const currentWeekCycle = computed(() => {
  const count = userReports.value.length;
  return String(Math.max(1, Math.ceil((count + 1) / 7))).padStart(2, '0');
});

// Latest Session Analysis from Real Database
const latestReport = computed(() => {
  if (!userReports.value || userReports.value.length === 0) return null;
  return [...userReports.value].sort((a, b) => (b.id || 0) - (a.id || 0))[0];
});

const totalUserSessions = computed(() => userReports.value.length);

// Vocal Fitness Score Calculation
const vocalFitness = computed(() => {
  if (!latestReport.value || latestReport.value.overall_score == null) return 0;
  const score = Math.round(Number(latestReport.value.overall_score));
  return Math.min(100, Math.max(0, score));
});

// Lowest Pillar Metric Detection for Dynamic Prescription
const lowestMetric = computed(() => {
  if (!latestReport.value) {
    return { key: 'uncalibrated', label: 'Belum Ada Sesi Rekaman', value: 0, targetNote: 'Belum Terkalibrasi' };
  }
  const rep = latestReport.value;
  const metrics = [
    { key: 'pitch_accuracy', label: 'Presisi Akurasi Pitch', value: Number(rep.pitch_accuracy ?? 0), targetNote: 'Passaggio C4 ke G4' },
    { key: 'stability', label: 'Stabilitas Nada dan Kualitas Suara', value: Number(rep.stability ?? 0), targetNote: 'Passaggio C5 ke E5' },
    { key: 'vibrato', label: 'Modulasi Frekuensi Vibrato', value: Number(rep.vibrato ?? 0), targetNote: 'Zona Nada Tengah E4 ke B4' },
    { key: 'breath_support', label: 'Dukungan Napas Subglotal', value: Number(rep.breath_support ?? 0), targetNote: 'Sustain Nada Panjang' },
    { key: 'resonance', label: 'Keseimbangan Formant Resonansi', value: Number(rep.resonance ?? 0), targetNote: 'Head Voice Register' }
  ];
  metrics.sort((a, b) => a.value - b.value);
  return metrics[0];
});

// Dynamic AI Coach briefing based on real database records
const coachBriefingNote = computed(() => {
  if (!activePlan.value) {
    return 'Belum ada kurikulum aktif yang digenerate oleh Maestro AI. Klik tombol Generate di bawah untuk memproses silabus latihan personal sesuai telemetri vokal Anda.';
  }
  if (!latestReport.value) {
    return `Kurikulum aktif: "${activePlan.value.title}". Fokus latihan utama adalah memperbaiki ${activePlan.value.target_weakness}.`;
  }
  const id = latestReport.value.id;
  const acc = (Number(latestReport.value.pitch_accuracy) || 0).toFixed(1);
  const score = Math.round(Number(latestReport.value.overall_score) || 0);
  const metric = lowestMetric.value;
  return `Berdasarkan evaluasi Sesi #${id} (Skor ${score}, Akurasi Pitch ${acc}%), kurikulum Maestro AI memprioritaskan ${activePlan.value.target_weakness} untuk mengatasi fluktuasi F0 pada register ${metric.targetNote}.`;
});

// -------------------------------------------------------------
// Backend Actions: Generate & Reset Curriculum Plan
// -------------------------------------------------------------
async function handleGenerateCurriculum() {
  if (isGenerating.value) return;
  isGenerating.value = true;
  try {
    const target = lowestMetric.value?.label ? `${lowestMetric.value.label} (${lowestMetric.value.value}%)` : 'Presisi Akurasi Pitch';
    const res = await api.generateCurriculum(target, null);
    if (res && res.syllabus) {
      activePlan.value = res;
    } else {
      await loadData();
    }
  } catch (err) {
    console.error('[VocalSense] Gagal membuat kurikulum:', err);
    alert('Gagal menghasilkan kurikulum: ' + (err.message || 'Layanan AI server error'));
  } finally {
    isGenerating.value = false;
  }
}

async function handleResetCurriculum() {
  if (!confirm('Apakah Anda yakin ingin mereset kurikulum latihan dan menghapus riwayat percakapan Maestro AI?')) return;
  isResetting.value = true;
  try {
    await Promise.all([
      api.resetCurriculumPlan(),
      api.resetCoachChatHistory(),
    ]);
    activePlan.value = null;
    coachMessages.value = [{ ...WELCOME_COACH_MSG }];
  } catch (err) {
    console.error('[VocalSense] Gagal mereset kurikulum & percakapan:', err);
  } finally {
    isResetting.value = false;
  }
}

const isCompletingDay = ref(false);
const drillModalOpen = ref(false);
const selectedDrillTask = ref(null);

function openVisualDrill(task) {
  selectedDrillTask.value = task;
  drillModalOpen.value = true;
}

function getTaskVisualPreview(task) {
  const bp = buildDrillBlueprint(task, userProfile.value, 0);
  const span = Math.max(4, bp.maxMidi - bp.minMidi);
  const w = 132;
  const h = 34;
  const points = bp.notes
    .map((n, idx) => {
      const x = bp.notes.length > 1 ? 6 + (idx / (bp.notes.length - 1)) * (w - 12) : w / 2;
      const y = 5 + ((bp.maxMidi - n.midi) / span) * (h - 10);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');
  const zoneLabel = bp.resonanceZone === 'head' ? 'Head' : (bp.resonanceZone === 'chest' ? 'Chest' : 'Mask');
  const noteRange = `${bp.notes[0]?.note || 'C4'}–${bp.notes.reduce((a, b) => (b.midi > a.midi ? b : a), bp.notes[0])?.note || 'G4'}`;
  return {
    typeLabel: bp.typeLabel,
    vowelGuide: bp.vowelGuide,
    zoneLabel,
    noteRange,
    bpm: bp.defaultBpm,
    points,
  };
}

async function handleCompleteDay(day) {
  if (isCompletingDay.value) return;
  isCompletingDay.value = true;
  try {
    const res = await api.completeCurriculumDay(day, activePlan.value?.id);
    if (res?.plan) {
      activePlan.value = res.plan;
    } else {
      await loadData();
    }
    if (drillModalOpen.value && selectedDrillTask.value?.day === day) {
      drillModalOpen.value = false;
    }
  } catch (err) {
    console.error('[VocalSense] Gagal menyelesaikan hari kurikulum:', err);
  } finally {
    isCompletingDay.value = false;
  }
}

// -------------------------------------------------------------
// WebAudio Real Demo Tone Synthesizer (659.3 Hz Target E5)
// -------------------------------------------------------------
const isPlayingDemo = ref(false);
const demoSecondsLeft = ref(8);
let demoAudioCtx = null;
let demoOscillator = null;
let demoGain = null;
let demoTimer = null;

function toggleAudioDemo() {
  if (isPlayingDemo.value) {
    stopAudioDemo();
    return;
  }
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    demoAudioCtx = new AudioCtx();
    demoOscillator = demoAudioCtx.createOscillator();
    demoGain = demoAudioCtx.createGain();

    demoOscillator.type = 'sine';
    demoOscillator.frequency.setValueAtTime(659.25, demoAudioCtx.currentTime);

    // Natural vocal vibrato LFO (5.5 Hz)
    const lfo = demoAudioCtx.createOscillator();
    const lfoGain = demoAudioCtx.createGain();
    lfo.frequency.setValueAtTime(5.5, demoAudioCtx.currentTime);
    lfoGain.gain.setValueAtTime(4.2, demoAudioCtx.currentTime);
    lfo.connect(demoOscillator.frequency);
    lfo.start();

    // Smooth envelope attack and release
    demoGain.gain.setValueAtTime(0.001, demoAudioCtx.currentTime);
    demoGain.gain.exponentialRampToValueAtTime(0.22, demoAudioCtx.currentTime + 0.3);

    demoOscillator.connect(demoGain);
    demoGain.connect(demoAudioCtx.destination);
    demoOscillator.start();

    isPlayingDemo.value = true;
    demoSecondsLeft.value = 8;

    demoTimer = setInterval(() => {
      demoSecondsLeft.value--;
      if (demoSecondsLeft.value <= 0) {
        stopAudioDemo();
      }
    }, 1000);
  } catch (err) {
    console.warn('[VocalSense] WebAudio demo error:', err);
  }
}

function stopAudioDemo() {
  if (demoTimer) clearInterval(demoTimer);
  demoTimer = null;
  if (demoGain && demoAudioCtx) {
    try {
      demoGain.gain.exponentialRampToValueAtTime(0.0001, demoAudioCtx.currentTime + 0.1);
    } catch {}
  }
  setTimeout(() => {
    try {
      if (demoOscillator) demoOscillator.stop();
      if (demoAudioCtx) demoAudioCtx.close();
    } catch {}
    demoOscillator = null;
    demoAudioCtx = null;
    isPlayingDemo.value = false;
    demoSecondsLeft.value = 8;
  }, 120);
}

// -------------------------------------------------------------
// Maestro AI Interactive Consultation (Powered by Built-in Backend AI)
// -------------------------------------------------------------
const userQuery = ref('');
const chatContainer = ref(null);
let nextLocalMsgSeq = 1;
const WELCOME_COACH_MSG = {
  id: 'welcome',
  role: 'ai',
  text: 'Halo, saya Maestro AI. Berdasarkan rekaman telemetri akustik Anda, saya siap memandu teknik vokal dan menjawab pertanyaan seputar latihan harian.'
};
const coachMessages = ref([{ ...WELCOME_COACH_MSG }]);

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function formatInlineMarkdown(escapedLine) {
  return escapedLine
    .replace(/`([^`]+)`/g, '<code class="px-1 py-0.5 rounded bg-white/[0.08] font-mono text-[10.5px] text-[#D5FF40]">$1</code>')
    .replace(/\*\*\*([^*]+?)\*\*\*/g, '<strong class="font-semibold italic text-white">$1</strong>')
    .replace(/\*\*([^*]+?)\*\*/g, '<strong class="font-semibold text-white">$1</strong>')
    .replace(/__([^_]+?)__/g, '<strong class="font-semibold text-white">$1</strong>')
    .replace(/(^|[\s(])\*([^*\s](?:[^*]*?[^*\s])?)\*(?=[\s).,!?:;]|$)/g, '$1<em class="italic text-[#F4F4F5]">$2</em>')
    .replace(/(^|[\s(])_([^_\s](?:[^_]*?[^_\s])?)_(?=[\s).,!?:;]|$)/g, '$1<em class="italic text-[#F4F4F5]">$2</em>');
}

function formatCoachMarkdown(rawText) {
  const escaped = escapeHtml(rawText).replace(/\r\n/g, '\n');
  const lines = escaped.split('\n');
  const htmlParts = [];

  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    if (!trimmed) {
      if (htmlParts.length > 0 && !htmlParts[htmlParts.length - 1].includes('chat-spacer')) {
        htmlParts.push('<div class="chat-spacer h-1.5"></div>');
      }
      continue;
    }

    if (/^(-{3,}|\*{3,})$/.test(trimmed)) {
      htmlParts.push('<hr class="my-2 border-white/[0.1]" />');
      continue;
    }

    const headingMatch = trimmed.match(/^#{1,4}\s+(.+)$/);
    if (headingMatch) {
      htmlParts.push(
        `<div class="font-semibold text-white text-[12px] mt-2 first:mt-0 mb-0.5">${formatInlineMarkdown(headingMatch[1])}</div>`
      );
      continue;
    }

    const bulletMatch = trimmed.match(/^[-*•]\s+(.+)$/);
    if (bulletMatch) {
      htmlParts.push(
        `<div class="flex items-start gap-1.5 pl-1 my-0.5"><span class="text-[#D5FF40] shrink-0 leading-relaxed">&bull;</span><span class="min-w-0 leading-relaxed">${formatInlineMarkdown(bulletMatch[1])}</span></div>`
      );
      continue;
    }

    const numberedMatch = trimmed.match(/^(\d+)\.\s+(.+)$/);
    if (numberedMatch) {
      htmlParts.push(
        `<div class="flex items-start gap-1.5 pl-0.5 my-0.5"><span class="font-mono text-[#D5FF40] font-semibold shrink-0 leading-relaxed">${numberedMatch[1]}.</span><span class="min-w-0 leading-relaxed">${formatInlineMarkdown(numberedMatch[2])}</span></div>`
      );
      continue;
    }

    htmlParts.push(`<p class="leading-relaxed">${formatInlineMarkdown(trimmed)}</p>`);
  }

  return htmlParts.join('');
}

async function scrollChatToBottom() {
  await nextTick();
  if (chatContainer.value) {
    chatContainer.value.scrollTo({
      top: chatContainer.value.scrollHeight,
      behavior: 'smooth',
    });
  }
}

async function askQuestion(q) {
  if (!q || !q.trim() || isChatLoading.value) return;
  const questionText = q.trim();
  coachMessages.value.push({ id: `local-${nextLocalMsgSeq++}`, role: 'user', text: questionText });
  userQuery.value = '';
  scrollChatToBottom();

  isChatLoading.value = true;
  scrollChatToBottom();
  try {
    const res = await api.chatWithMaestro(questionText);
    if (res && res.reply) {
      coachMessages.value.push({
        id: res.ai_message_id ?? `local-${nextLocalMsgSeq++}`,
        role: 'ai',
        text: res.reply
      });
    } else {
      coachMessages.value.push({
        id: `local-${nextLocalMsgSeq++}`,
        role: 'ai',
        text: 'Maestro AI telah menerima pertanyaan Anda, namun respon tidak tersedia.'
      });
    }
  } catch (err) {
    console.warn('[VocalSense] Chat error:', err);
    coachMessages.value.push({
      id: `local-${nextLocalMsgSeq++}`,
      role: 'ai',
      text: 'Gagal menghubungi Maestro AI: ' + (err.message || 'Periksa koneksi server.')
    });
  } finally {
    isChatLoading.value = false;
    scrollChatToBottom();
  }
}

async function loadData() {
  isLoading.value = true;
  try {
    const [reportsRes, planRes, profRes, chatRes] = await Promise.allSettled([
      api.getReports(),
      api.getActiveCurriculumPlan(),
      api.getProfile(),
      api.getCoachChatHistory(),
    ]);
    if (reportsRes.status === 'fulfilled' && Array.isArray(reportsRes.value)) {
      userReports.value = reportsRes.value;
    }
    if (planRes.status === 'fulfilled') {
      activePlan.value = planRes.value?.plan || null;
      isPlanLocked.value = Boolean(planRes.value?.is_locked);
    } else {
      activePlan.value = null;
      isPlanLocked.value = false;
    }
    if (profRes.status === 'fulfilled' && profRes.value) {
      userProfile.value = profRes.value.profile || profRes.value;
    }
    if (chatRes.status === 'fulfilled' && Array.isArray(chatRes.value?.messages) && chatRes.value.messages.length > 0) {
      coachMessages.value = [
        { ...WELCOME_COACH_MSG },
        ...chatRes.value.messages.map((m) => ({
          id: m.id,
          role: m.role === 'user' ? 'user' : 'ai',
          text: m.text
        }))
      ];
      scrollChatToBottom();
    } else {
      coachMessages.value = [{ ...WELCOME_COACH_MSG }];
    }
  } catch (err) {
    console.warn('[VocalSense] Error fetching curriculum data:', err);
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
  <!-- Full Screen Studio DAW Flex Layout (Boxless, Fluid, 100% Viewport) -->
  <div class="min-h-screen lg:h-screen lg:max-h-screen bg-[#0E0E0D] text-white font-['Poppins',sans-serif] flex flex-col p-3.5 sm:p-6 select-none overflow-y-auto lg:overflow-hidden relative selection:bg-[#D5FF40] selection:text-[#0E0E0D]">
    
    <!-- 1. Screen Header (Clean & Boxless Studio Bar) -->
    <header class="w-full min-h-[52px] border-b border-white/[0.08] flex items-center justify-between gap-2 sm:gap-3 shrink-0 mb-3 pb-2 z-10">
      <div class="flex items-center gap-2.5 sm:gap-3 min-w-0">
        <!-- Drawer Button -->
        <button
          type="button"
          class="w-8 h-8 rounded-[6px] bg-white/[0.04] hover:bg-white/[0.08] hover:text-[#D5FF40] flex items-center justify-center text-[#C0C2B8] transition-colors cursor-pointer shrink-0"
          @click="isNavOpen = !isNavOpen"
          title="Menu Navigasi VocalSense"
        >
          <span class="material-symbols-rounded text-[18px]">menu</span>
        </button>

        <div class="flex flex-col justify-center min-w-0">
          <span class="text-[11px] font-semibold text-[#D5FF40] truncate">
            Kurikulum Vokal Personal ({{ activePlan ? `Siklus ${activePlan.duration_days} Hari` : 'Belum Dibuat' }})
          </span>
          <h1 class="text-sm sm:text-[16px] font-semibold text-white tracking-tight leading-tight truncate">
            Rencana Latihan Harian & Panduan Maestro AI
          </h1>
        </div>
      </div>

      <div class="flex items-center gap-2 sm:gap-3 shrink-0">
        <div class="h-[28px] px-3 rounded-full bg-[#1F2818] border border-[#2E3D1E] items-center gap-1.5 hidden lg:flex whitespace-nowrap">
          <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40]"></span>
          <span class="text-[10.5px] font-semibold text-[#D5FF40]">
            {{ totalUserSessions > 0 ? `Kebugaran Vokal ${vocalFitness}% (Terverifikasi DSP)` : 'Kebugaran Vokal --% (Belum Ada Rekaman)' }}
          </span>
        </div>

        <router-link
          to="/studio"
          class="h-[34px] px-3 sm:px-4 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[11px] font-bold flex items-center justify-center whitespace-nowrap shrink-0 transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-95"
        >
          <span class="sm:hidden">Studio</span>
          <span class="hidden sm:inline">Mulai Sesi Studio</span>
        </router-link>
      </div>
    </header>

    <!-- 2. Main Studio Canvas -->
    
    <!-- A. STATE TERKUNCI KHUSUS FREE TIER (Wide Studio Split Layout, VocalSense Tokens) -->
    <main v-if="(isFreeUser || isPlanLocked) && !isLoading" class="w-full flex-1 min-h-0 flex flex-col justify-between overflow-y-auto">
      <div class="w-full flex-1 min-h-0 flex items-center justify-center py-6">
        <div class="w-full max-w-[1220px] rounded-[16px] bg-gradient-to-b from-[#161714] to-[#0F100E] border border-[#282824] shadow-[0_28px_72px_rgba(0,0,0,0.72),inset_0_1px_0_rgba(255,255,255,0.07)] overflow-hidden grid grid-cols-1 lg:grid-cols-12 items-stretch">

          <!-- Left 6-col: Upgrade Proposition & Honest Tier Comparison -->
          <div class="lg:col-span-6 p-7 sm:p-10 flex flex-col justify-between gap-7">
            <div class="flex flex-col gap-4">
              <div class="flex items-center justify-between gap-3">
                <div class="flex items-center gap-2.5">
                  <img src="/favicon.svg" alt="VocalSense AI" class="w-6 h-6 object-contain" />
                  <span class="text-xs text-[#D5FF40] font-semibold">Akses Pro Studio</span>
                </div>
                <span class="px-2.5 py-1 rounded-[6px] bg-[#191917] border border-[#282824] text-[11px] text-[#A1A1AA]">
                  <span class="font-mono tabular-nums text-white">Rp 79.000</span> / bln via DOKU
                </span>
              </div>

              <h2 class="text-2xl sm:text-[32px] font-bold text-white tracking-[-0.02em] leading-[1.14]">
                Kurikulum Latihan &amp; Maestro AI
              </h2>

              <p class="text-sm text-[#C0C2B8] leading-relaxed">
                Akun Free Anda mencakup Chromatic Tuner, Vocal Range Finder, serta 3x rekaman dan simpan rapor. Buka Pro Studio untuk mendapatkan silabus latihan harian personal, panduan visual interaktif dengan mikrofon, dan konsultasi Maestro AI berbasis data DSP Anda.
              </p>

              <!-- Clean Hairline Comparison (VocalSense Studio Tokens) -->
              <div class="divide-y divide-[#282824] border-y border-[#282824] text-xs sm:text-sm mt-1">
                <div class="py-3 grid grid-cols-12 items-center gap-2">
                  <span class="col-span-6 text-[#C0C2B8]">Chromatic Tuner &amp; Range Finder</span>
                  <span class="col-span-3 text-xs text-[#A1A1AA] text-right">Free</span>
                  <span class="col-span-3 text-xs text-[#D5FF40] font-semibold text-right">Pro Studio</span>
                </div>
                <div class="py-3 grid grid-cols-12 items-center gap-2">
                  <span class="col-span-6 text-[#C0C2B8]">Batas Rekaman &amp; Rapor</span>
                  <span class="col-span-3 text-xs text-[#A1A1AA] text-right"><span class="font-mono tabular-nums">3x</span> (<span class="font-mono tabular-nums">60</span>d)</span>
                  <span class="col-span-3 text-xs text-[#D5FF40] font-semibold text-right">Tanpa Batas</span>
                </div>
                <div class="py-3 grid grid-cols-12 items-center gap-2">
                  <span class="col-span-6 text-white font-medium">Silabus Harian &amp; Panduan Visual</span>
                  <span class="col-span-3 text-xs text-[#6E7179] text-right">Terkunci</span>
                  <span class="col-span-3 text-xs text-[#D5FF40] font-semibold text-right">Aktif Penuh</span>
                </div>
                <div class="py-3 grid grid-cols-12 items-center gap-2">
                  <span class="col-span-6 text-white font-medium">Konsultasi Maestro AI Vokal</span>
                  <span class="col-span-3 text-xs text-[#6E7179] text-right">Terkunci</span>
                  <span class="col-span-3 text-xs text-[#D5FF40] font-semibold text-right">Aktif Penuh</span>
                </div>
              </div>
            </div>

            <!-- Action CTAs -->
            <div class="flex flex-wrap items-center gap-3">
              <router-link
                to="/billing"
                class="min-h-[44px] px-6 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#141413] text-sm font-bold inline-flex items-center justify-center transition-colors active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
              >
                Tingkatkan ke Pro Studio
              </router-link>

              <router-link
                to="/studio"
                class="min-h-[44px] px-5 rounded-[8px] bg-[#191917] hover:bg-[#232320] border border-[#282824] hover:border-[#3F3F3E] text-white text-sm font-medium inline-flex items-center justify-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
              >
                Kembali ke Studio
              </router-link>
            </div>
          </div>

          <!-- Right 6-col: Editorial Visual Preview of Pro Curriculum -->
          <div class="lg:col-span-6 relative min-h-[360px] bg-[#0B0B0A] border-t lg:border-t-0 lg:border-l border-[#282824] overflow-hidden flex flex-col justify-between">
            <img
              src="/visual-vocal-practice.jpg"
              alt="Sesi latihan vokal studio dengan panduan Maestro AI"
              class="absolute inset-0 w-full h-full object-cover opacity-55"
            />
            <div
              class="absolute inset-0"
              style="background: linear-gradient(to top, #0E0E0D 22%, rgba(14,14,13,0.72) 60%, rgba(14,14,13,0.35) 100%);"
              aria-hidden="true"
            ></div>

            <div class="relative p-7 sm:p-9 flex items-center justify-between text-xs">
              <span class="px-2.5 py-1 rounded-[6px] bg-[#0E0E0D]/85 border border-[#282824] text-[#D5FF40] font-medium">
                Pratinjau Pro Studio
              </span>
              <span class="text-[#C0C2B8]">DSP YIN v2.4 + Gemini AI</span>
            </div>

            <div class="relative p-7 sm:p-9 flex flex-col gap-4">
              <div class="text-xs font-medium text-[#A1A1AA]">Yang Anda dapatkan di halaman ini</div>
              <div class="divide-y divide-white/[0.1] border-t border-white/[0.1]">
                <div class="py-3">
                  <div class="text-sm font-semibold text-white">01. Silabus Latihan Adaptif 5 hingga 14 Hari</div>
                  <p class="text-xs text-[#C0C2B8] mt-0.5 leading-relaxed">
                    Disusun otomatis dari kelemahan akustik sesi terakhir Anda (pitch, resonansi, vibrato, atau kontrol napas).
                  </p>
                </div>
                <div class="py-3">
                  <div class="text-sm font-semibold text-white">02. Panduan Visual Interaktif &amp; Pacer Napas</div>
                  <p class="text-xs text-[#C0C2B8] mt-0.5 leading-relaxed">
                    Piano roll nada target dengan deteksi mikrofon langsung, pengatur tempo BPM, dan transpose kunci.
                  </p>
                </div>
                <div class="py-3">
                  <div class="text-sm font-semibold text-white">03. Konsultasi Teknis Maestro AI</div>
                  <p class="text-xs text-[#C0C2B8] mt-0.5 leading-relaxed">
                    Diskusikan kendala passaggio, laring, atau teknik vokal kapan saja berdasarkan histori rekaman Anda.
                  </p>
                </div>
              </div>
            </div>
          </div>

        </div>
      </div>

      <footer class="w-full h-[36px] flex items-center justify-between text-[11px] text-[#A1A1AA] shrink-0 border-t border-[#282824] pt-2">
        <span>Akun Free: 3x Rekaman &amp; Rapor Tersimpan, Upgrade via DOKU Checkout</span>
        <span class="hidden sm:inline">VocalSense AI / Workstation Bio-Akustik</span>
      </footer>
    </main>

    <!-- B. STATE KOSONG PRO (Centered Boxless Hero) -->
    <main v-else-if="!activePlan && !isLoading" class="w-full flex-1 min-h-0 flex flex-col justify-between overflow-hidden">
      <div class="w-full flex-1 min-h-0 flex items-center justify-center p-4">
        <div class="w-full max-w-[560px] text-center flex flex-col items-center gap-4">
          <div class="w-12 h-12 rounded-full bg-[#D5FF40]/10 flex items-center justify-center text-[#D5FF40]">
            <span class="material-symbols-rounded text-[24px]">graphic_eq</span>
          </div>

          <div class="space-y-1.5">
            <h2 class="text-[20px] font-semibold text-white tracking-tight">
              Studio Rekam Siap Digunakan
            </h2>
            <p class="text-[12px] text-[#A1A1AA] max-w-[440px] mx-auto leading-relaxed">
              {{ latestReport ? `Sesi #${latestReport.id} terdeteksi. Maestro AI siap menganalisis telemetri akustik Anda dan menyusun rencana latihan vokal personal adaptif.` : 'Selesaikan rekaman vokal pertama Anda di Studio untuk memicu kurikulum AI personal.' }}
            </p>
          </div>

          <div class="flex items-center gap-3 pt-2">
            <button
              type="button"
              @click="handleGenerateCurriculum"
              :disabled="isGenerating"
              class="h-[42px] px-6 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] disabled:opacity-50 text-[#191917] text-[13px] font-bold flex items-center justify-center gap-2 transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-95"
            >
              <span v-if="isGenerating" class="material-symbols-rounded animate-spin text-[16px] text-[#191917]">progress_activity</span>
              <span>{{ isGenerating ? 'Gemini AI Sedang Menganalisis...' : 'Generate Latihan AI' }}</span>
            </button>

            <router-link
              to="/studio"
              class="h-[42px] px-5 rounded-[8px] bg-white/[0.05] hover:bg-white/[0.1] text-white text-[12.5px] font-medium flex items-center justify-center transition-colors cursor-pointer"
            >
              <span>Mulai Rekam di Studio</span>
            </router-link>
          </div>
        </div>
      </div>

      <footer class="w-full min-h-[32px] py-1.5 flex flex-wrap items-center justify-between gap-2 text-[10.5px] text-[#A1A1AA] shrink-0 border-t border-white/[0.04]">
        <div class="flex items-center gap-1.5">
          <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
          <span>Rapor Terverifikasi & Tersimpan di Cloud</span>
        </div>
        <div class="hidden sm:block">
          <span>Mesin Analisis: DSP YIN v2.4 dengan Google Gemini</span>
        </div>
      </footer>
    </main>

    <!-- B. STATE AKTIF (Boxless DAW 2-Column Split: Filling Full Screen on Desktop, Smooth Scroll on Mobile) -->
    <main v-else-if="activePlan" class="w-full flex-1 min-h-0 flex flex-col lg:flex-row gap-6 lg:gap-8 overflow-visible lg:overflow-hidden">
      
      <!-- LEFT: Timeline / Tasks Column (Boxless, Fluid) -->
      <section class="w-full lg:flex-[1.25] lg:h-full min-h-0 flex flex-col lg:border-r lg:border-white/[0.06] lg:pr-6">
        
        <!-- Header row -->
        <div class="flex items-start sm:items-center justify-between gap-2 pb-3 shrink-0">
          <div class="min-w-0">
            <h2 class="text-[14px] font-semibold text-white leading-snug">
              Daftar Tugas Latihan: {{ activePlan.title }}
            </h2>
            <span class="text-[11px] text-[#A1A1AA] block mt-0.5">
              Fokus {{ activePlan.target_weakness }} (Siklus {{ activePlan.duration_days }} Hari)
            </span>
          </div>

          <button
            type="button"
            @click="handleResetCurriculum"
            :disabled="isResetting"
            class="h-[26px] px-2.5 rounded-[4px] bg-white/[0.04] hover:bg-[#221010] text-[#A1A1AA] hover:text-[#EF4444] text-[10.5px] font-medium whitespace-nowrap shrink-0 transition-colors flex items-center gap-1 cursor-pointer"
            title="Reset Kurikulum dari Database"
          >
            <span>{{ isResetting ? 'Mereset...' : 'Reset' }}</span>
          </button>
        </div>

        <!-- Boxless Timeline Task Stream -->
        <div class="flex-1 min-h-0 lg:overflow-y-auto space-y-2 lg:pr-2">
          <template v-for="(task, idx) in activePlan.syllabus" :key="idx">
            
            <!-- Priority Active Task (Ready): Subtle accent wash, left lime bar -->
            <div
              v-if="task.status === 'ready'"
              class="border-l-2 border-[#D5FF40] bg-white/[0.03] pl-4 pr-3 py-3 rounded-r-[6px] transition-colors"
            >
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-1.5 text-[#D5FF40] font-bold text-[11px]">
                  <span class="w-2 h-2 rounded-full bg-[#D5FF40]"></span>
                  <span>Hari ke-{{ task.day }} (Tugas Prioritas)</span>
                </div>
                <span class="text-[#A1A1AA] text-[10.5px] font-medium">
                  {{ task.duration_minutes }} Menit
                </span>
              </div>

              <div class="mt-1.5 mb-2">
                <div class="text-[14px] sm:text-[15px] font-semibold text-white">
                  {{ task.focus }}
                </div>
                <p class="text-[11.5px] text-[#C4C7BA] leading-relaxed mt-0.5">
                  {{ task.exercise }}
                </p>
              </div>

              <!-- Compact Visual Pitch Contour Preview Strip -->
              <div
                @click="openVisualDrill(task)"
                class="my-2.5 rounded-[8px] bg-[#111110] border border-white/[0.07] hover:border-[#D5FF40]/60 px-3 py-2 flex items-center justify-between gap-3 cursor-pointer transition-colors group"
                title="Klik untuk membuka Panduan Visual Interaktif"
              >
                <div class="flex items-center gap-3 min-w-0">
                  <svg viewBox="0 0 132 34" class="w-[116px] h-[30px] shrink-0 overflow-visible">
                    <line x1="0" y1="17" x2="132" y2="17" stroke="rgba(255,255,255,0.08)" stroke-dasharray="2 3" />
                    <polyline
                      :points="getTaskVisualPreview(task).points"
                      fill="none"
                      stroke="#D5FF40"
                      stroke-width="2"
                      stroke-linecap="round"
                      stroke-linejoin="round"
                    />
                  </svg>
                  <div class="min-w-0">
                    <div class="text-[11px] font-semibold text-white group-hover:text-[#D5FF40] transition-colors truncate">
                      {{ getTaskVisualPreview(task).typeLabel }} ({{ getTaskVisualPreview(task).noteRange }})
                    </div>
                    <div class="text-[10px] text-[#A1A1AA] truncate">
                      {{ getTaskVisualPreview(task).vowelGuide }}, resonansi {{ getTaskVisualPreview(task).zoneLabel }}, <span class="font-mono tabular-nums">{{ getTaskVisualPreview(task).bpm }}</span> BPM
                    </div>
                  </div>
                </div>
                <span class="material-symbols-rounded text-[18px] text-[#D5FF40] shrink-0">play_circle</span>
              </div>

              <div class="flex flex-wrap items-center gap-2 mt-2 pt-1">
                <button
                  type="button"
                  @click="openVisualDrill(task)"
                  class="h-[32px] px-4 rounded-[5px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[11px] font-bold flex items-center justify-center gap-1.5 transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-[0.98]"
                >
                  <span class="material-symbols-rounded text-[15px]">graphic_eq</span>
                  <span>Panduan Visual Interaktif</span>
                </button>

                <router-link
                  to="/studio"
                  class="h-[32px] px-3.5 rounded-[5px] bg-white/[0.06] hover:bg-white/[0.12] text-white text-[11px] font-semibold flex items-center justify-center transition-colors cursor-pointer"
                >
                  <span>Rekam di Studio</span>
                </router-link>

                <button
                  type="button"
                  :disabled="isCompletingDay"
                  @click="handleCompleteDay(task.day)"
                  class="h-[32px] px-3 rounded-[5px] bg-white/[0.04] hover:bg-white/[0.1] text-[#D5FF40] text-[11px] font-semibold flex items-center justify-center transition-colors cursor-pointer disabled:opacity-50"
                  title="Tandai latihan hari ini telah selesai"
                >
                  <span>{{ isCompletingDay ? 'Menyimpan...' : 'Tandai Selesai' }}</span>
                </button>
              </div>
            </div>

            <!-- Completed Task: Clean borderless list row -->
            <div
              v-else-if="task.status === 'completed'"
              class="border-b border-white/[0.04] pl-4 pr-3 py-2.5 opacity-75 hover:opacity-100 transition-opacity"
            >
              <div class="flex items-center justify-between text-[10.5px]">
                <div class="flex items-center gap-1.5 text-[#D5FF40] font-medium">
                  <span class="material-symbols-rounded text-[#D5FF40] text-[14px]">check</span>
                  <span>Hari Ke-{{ task.day }} Selesai</span>
                </div>
                <div class="flex items-center gap-2.5">
                  <button
                    type="button"
                    @click="openVisualDrill(task)"
                    class="text-[10px] font-semibold text-[#D5FF40] hover:underline cursor-pointer"
                  >
                    Ulangi Visual
                  </button>
                  <span class="text-[#A1A1AA]">{{ task.duration_minutes }} Menit</span>
                </div>
              </div>
              <div class="text-[13px] font-medium text-white mt-0.5">
                {{ task.focus }}
              </div>
              <div class="text-[11px] text-[#A1A1AA] line-clamp-1 mt-0.5">
                {{ task.exercise }}
              </div>
            </div>

            <!-- Pending Task: Calm muted list row -->
            <div
              v-else
              class="border-b border-white/[0.04] pl-4 pr-3 py-2.5 opacity-65 hover:opacity-95 transition-opacity"
            >
              <div class="flex items-center justify-between text-[10.5px]">
                <span class="text-[#A1A1AA]">Jadwal Hari Ke-{{ task.day }}</span>
                <div class="flex items-center gap-2.5">
                  <button
                    type="button"
                    @click="openVisualDrill(task)"
                    class="text-[10px] font-medium text-[#C0C2B8] hover:text-[#D5FF40] cursor-pointer"
                  >
                    Pratinjau Visual
                  </button>
                  <span class="text-[#A1A1AA] text-[10px]">{{ task.duration_minutes }} Menit</span>
                </div>
              </div>
              <div class="text-[13px] font-medium text-white mt-0.5">
                {{ task.focus }}
              </div>
              <div class="text-[11px] text-[#A1A1AA] line-clamp-1 mt-0.5">
                {{ task.exercise }}
              </div>
            </div>

          </template>
        </div>

        <div class="pt-2 text-[10px] text-[#A1A1AA] shrink-0 border-t border-white/[0.04] mt-auto">
          <span>Kurikulum dianalisis secara dinamis oleh Maestro AI berdasarkan telemetri bio-akustik.</span>
        </div>
      </section>

      <!-- RIGHT: Maestro AI Consultation Column (Boxless, Fluid) -->
      <section class="w-full lg:flex-1 lg:h-full min-h-[420px] lg:min-h-0 flex flex-col gap-3 pt-4 lg:pt-0 border-t border-white/[0.08] lg:border-t-0">
        
        <!-- Upper Editorial Briefing -->
        <div class="shrink-0 space-y-2 pb-1">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex flex-wrap items-center gap-x-2 gap-y-0.5 min-w-0">
              <span class="w-2 h-2 rounded-full bg-[#D5FF40] shrink-0"></span>
              <span class="text-[13px] font-bold text-white whitespace-nowrap">Maestro AI Vokal</span>
              <span class="text-[10px] text-[#A1A1AA] hidden sm:inline">(Instruktur Pribadi Gemini)</span>
            </div>
            <div class="text-[10.5px] text-[#D5FF40] font-medium whitespace-nowrap shrink-0">
              {{ totalUserSessions > 0 ? `Sesi #${latestReport ? latestReport.id : '01'} Terdeteksi` : 'Mode Panduan' }}
            </div>
          </div>

          <p class="text-[11.5px] text-[#C4C7BA] leading-relaxed">
            {{ coachBriefingNote }}
          </p>

          <!-- Inline Audio Pill Player -->
          <div class="flex items-center gap-3 pt-0.5">
            <button
              type="button"
              @click="toggleAudioDemo"
              class="h-[28px] px-3.5 rounded-full bg-white/[0.05] hover:bg-white/[0.1] text-white text-[10.5px] font-semibold flex items-center gap-2 cursor-pointer transition-colors active:scale-95 shrink-0"
              :class="{'bg-[#D5FF40]/20 text-[#D5FF40]': isPlayingDemo }"
            >
              <span v-if="!isPlayingDemo" class="material-symbols-rounded text-[14px]">play_arrow</span>
              <span v-else class="material-symbols-rounded text-[14px]">pause</span>
              <span>{{ isPlayingDemo ? `Berhenti (${demoSecondsLeft}s)` : 'Contoh Audio E5 (659 Hz)' }}</span>
            </button>
            <span class="text-[10.5px] text-[#A1A1AA] truncate">
              Transisi resonansi Ah ke Uh
            </span>
          </div>
        </div>

        <!-- Lower Chat Stream: fills all remaining space flex-1 min-h-0 -->
        <div class="flex-1 min-h-0 flex flex-col gap-2 pt-2 border-t border-white/[0.06]">
          <div class="text-[11px] font-semibold text-[#A1A1AA] shrink-0 flex items-center justify-between">
            <span>Konsultasi Maestro AI:</span>
            <span v-if="isChatLoading" class="text-[10px] text-[#D5FF40] animate-pulse">Gemini sedang merespons...</span>
          </div>

          <!-- Message stream: Open, breathable, auto-scrolling -->
          <div
            ref="chatContainer"
            class="flex-1 min-h-[240px] max-h-[420px] lg:max-h-none lg:min-h-0 overflow-y-auto pr-2"
          >
            <TransitionGroup name="chat-msg" tag="div" class="flex flex-col gap-2.5 pb-1">
              <div
                v-for="msg in coachMessages"
                :key="msg.id"
                class="p-3 rounded-[8px] text-[11.5px] leading-relaxed border"
                :class="msg.role === 'user'
                  ? 'bg-[#D5FF40]/10 border-[#D5FF40]/20 text-[#D5FF40] ml-6 self-end'
                  : 'bg-white/[0.03] border-white/[0.06] text-[#E0E2D8] mr-2'"
              >
                <div class="text-[10px] font-bold mb-1 opacity-70">
                  {{ msg.role === 'user' ? 'Anda' : 'Maestro AI' }}
                </div>
                <div v-if="msg.role === 'user'" class="select-text whitespace-pre-line">{{ msg.text }}</div>
                <div
                  v-else
                  class="select-text space-y-1 break-words"
                  v-html="formatCoachMarkdown(msg.text)"
                ></div>
              </div>

              <!-- Animated Typing Indicator -->
              <div
                v-if="isChatLoading"
                key="maestro-typing"
                class="p-3 rounded-[8px] text-[11.5px] bg-white/[0.03] border border-white/[0.06] text-[#E0E2D8] mr-2 self-start"
              >
                <div class="text-[10px] font-bold mb-1.5 opacity-70">Maestro AI</div>
                <div class="flex items-center gap-1.5 h-4">
                  <span class="typing-dot w-1.5 h-1.5 rounded-full bg-[#D5FF40]"></span>
                  <span class="typing-dot w-1.5 h-1.5 rounded-full bg-[#D5FF40]" style="animation-delay: 0.16s"></span>
                  <span class="typing-dot w-1.5 h-1.5 rounded-full bg-[#D5FF40]" style="animation-delay: 0.32s"></span>
                </div>
              </div>
            </TransitionGroup>
          </div>

          <!-- Bottom Command Bar -->
          <form @submit.prevent="askQuestion(userQuery)" class="h-[42px] rounded-[8px] bg-white/[0.04] border border-white/[0.1] px-3 flex items-center justify-between gap-2 shrink-0 focus-within:border-[#D5FF40] transition-colors">
            <input
              v-model="userQuery"
              type="text"
              placeholder="Tanyakan kendala teknis vokal..."
              class="flex-1 bg-transparent text-[11.5px] text-white placeholder-[#A1A1AA] focus:outline-none"
            />
            <button
              type="submit"
              :disabled="isChatLoading || !userQuery.trim()"
              class="w-7 h-7 rounded-[5px] bg-[#D5FF40] hover:bg-[#c6f030] disabled:opacity-30 text-[#191917] flex items-center justify-center cursor-pointer transition-colors shrink-0"
              title="Kirim Pertanyaan"
            >
              <span class="material-symbols-rounded text-[14px]">send</span>
            </button>
          </form>
        </div>

      </section>

    </main>

    <InteractiveVocalDrillModal
      :visible="drillModalOpen"
      :task="selectedDrillTask"
      :profile="userProfile"
      :completing="isCompletingDay"
      @close="drillModalOpen = false"
      @complete="handleCompleteDay"
    />

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Kurikulum AI dan Tugas Latihan"
      page-subtitle="Rencana Preskriptif Maestro AI"
      status-badge="Progres Tersimpan"
      @close="isNavOpen = false"
    />

  </div>
</template>

<style scoped>
.chat-msg-enter-active {
  transition: opacity 0.28s cubic-bezier(0.16, 1, 0.3, 1), transform 0.28s cubic-bezier(0.16, 1, 0.3, 1);
}
.chat-msg-leave-active {
  transition: opacity 0.16s ease, transform 0.16s ease;
}
.chat-msg-enter-from {
  opacity: 0;
  transform: translateY(10px) scale(0.98);
}
.chat-msg-leave-to {
  opacity: 0;
  transform: translateY(-4px) scale(0.98);
}
.chat-msg-move {
  transition: transform 0.24s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes maestroTypingBounce {
  0%, 80%, 100% {
    opacity: 0.3;
    transform: translateY(0) scale(0.85);
  }
  40% {
    opacity: 1;
    transform: translateY(-3px) scale(1.1);
  }
}

.typing-dot {
  animation: maestroTypingBounce 1.1s infinite ease-in-out;
}
</style>
