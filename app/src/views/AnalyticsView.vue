<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { api, getStoredUser, clearAuth, isAdminUser } from '../api/client';
import { NOTE_NAMES, midiToName } from '../utils/pitch';
import SessionReportModal from '../components/SessionReportModal.vue';
import ExerciseCatalogModal from '../components/ExerciseCatalogModal.vue';
import DrillDetailModal from '../components/DrillDetailModal.vue';
import MilestoneCelebrationModal from '../components/MilestoneCelebrationModal.vue';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import UserAvatar from '../components/UserAvatar.vue';
import { getLocalTakesCount, clearAllAudioTakes } from '@/lib/audioStorage';

const router = useRouter();
const route = useRoute();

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
  router.push('/login');
}

// -------------------------------------------------------------
// Pitch & Note Helpers
// -------------------------------------------------------------
function noteNameToMidi(name) {
  if (!name || typeof name !== 'string') return 0;
  const m = name.trim().match(/^([A-G][#b]?)(-?\d+)$/i);
  if (!m) return 0;
  let note = m[1].toUpperCase();
  const oct = parseInt(m[2], 10);
  if (note === 'DB') note = 'C#';
  else if (note === 'EB') note = 'D#';
  else if (note === 'GB') note = 'F#';
  else if (note === 'AB') note = 'G#';
  else if (note === 'BB') note = 'A#';
  const idx = NOTE_NAMES.indexOf(note);
  if (idx < 0) return 0;
  return (oct + 1) * 12 + idx;
}

// -------------------------------------------------------------
// Realtime Data State & Time Filter (Screen_02 FigCraft)
// -------------------------------------------------------------
const isLoading = ref(true);
const filterOptions = [
  { label: '7 Hari Terakhir', days: 7 },
  { label: '30 Hari Terakhir', days: 30 },
  { label: '90 Hari Terakhir', days: 90 },
  { label: 'Semua Waktu', days: 0 }
];
const filterDays = ref('30 Hari Terakhir');
const isFilterDropdownOpen = ref(false);
const userReports = ref([]);
const userProfile = ref(null);

function selectFilter(optionLabel) {
  filterDays.value = optionLabel;
  isFilterDropdownOpen.value = false;
}

function handleGlobalClick(e) {
  if (isFilterDropdownOpen.value && !e.target.closest('.filter-dropdown-wrapper')) {
    isFilterDropdownOpen.value = false;
  }
}

// Reactive Time-Filtered Reports
const filteredReports = computed(() => {
  const opt = filterOptions.find(o => o.label === filterDays.value);
  if (!opt || opt.days === 0) return userReports.value;
  const cutoff = Date.now() - opt.days * 24 * 60 * 60 * 1000;
  return userReports.value.filter(r => {
    if (!r.created_at) return true;
    return new Date(r.created_at).getTime() >= cutoff;
  });
});

// Hero Metrics (Computed 100% from Filtered Real Data)
const totalSessionsCount = computed(() => filteredReports.value.length);

const avgConservatoryScore = computed(() => {
  if (filteredReports.value.length === 0) return 0;
  const sum = filteredReports.value.reduce((acc, r) => acc + (Number(r.overall_score) || 0), 0);
  return Math.round(sum / filteredReports.value.length);
});

const vocalFachType = computed(() => {
  const p = userProfile.value?.profile || userProfile.value;
  if (p?.vocal_fach) return p.vocal_fach;
  if (p?.voice_type) return p.voice_type;
  if (storedUser.value?.voice_type) return storedUser.value.voice_type;
  return 'Belum Dikalibrasi';
});

// Real Streak Computation
const practiceStreakDays = computed(() => {
  if (!userReports.value || userReports.value.length === 0) return 0;
  const dateSet = new Set(
    userReports.value
      .filter(r => r.created_at)
      .map(r => new Date(r.created_at).toLocaleDateString('sv-SE'))
  );
  if (dateSet.size === 0) return 0;

  const todayStr = new Date().toLocaleDateString('sv-SE');
  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  const yesterdayStr = yesterday.toLocaleDateString('sv-SE');

  if (!dateSet.has(todayStr) && !dateSet.has(yesterdayStr)) {
    return 0;
  }

  let streak = 0;
  let checkDate = dateSet.has(todayStr) ? new Date() : yesterday;
  while (true) {
    const curStr = checkDate.toLocaleDateString('sv-SE');
    if (dateSet.has(curStr)) {
      streak++;
      checkDate.setDate(checkDate.getDate() - 1);
    } else {
      break;
    }
  }
  return streak;
});

const streakSubtext = computed(() => {
  const s = practiceStreakDays.value;
  if (s === 0) return 'Mulai sesi latihan baru hari ini';
  if (s === 1) return 'Konsisten berlatih hari ini, awal yang bagus';
  return `${s} hari berturut-turut, pertahankan rekor`;
});

// Real Vocal Range & Tessitura Computation
const rangeInfo = computed(() => {
  const noteMidis = [];
  filteredReports.value.forEach(r => {
    if (r.notes_detected) {
      const parts = String(r.notes_detected).split(/[,•\s]+/).filter(Boolean);
      parts.forEach(p => {
        const m = noteNameToMidi(p);
        if (m > 0) noteMidis.push(m);
      });
    }
  });

  if (noteMidis.length === 0) {
    if (userProfile.value?.lowest_note && userProfile.value?.highest_note) {
      const minM = noteNameToMidi(userProfile.value.lowest_note);
      const maxM = noteNameToMidi(userProfile.value.highest_note);
      const semi = maxM - minM;
      return {
        span: `${userProfile.value.lowest_note} hingga ${userProfile.value.highest_note} (${semi} Semitone)`,
        tessitura: `Tessitura ${userProfile.value.lowest_note} hingga ${midiToName(minM + 7)}`,
        expansion: `Rentang ${semi} Semitone`,
        percent: Math.min(100, Math.max(25, Math.round((semi / 36) * 100)))
      };
    }
    return {
      span: 'Belum terdeteksi',
      tessitura: 'Rekam vokal di Studio untuk analisis',
      expansion: '0 Semitone',
      percent: 10
    };
  }

  const minMidi = Math.min(...noteMidis);
  const maxMidi = Math.max(...noteMidis);
  const minNote = midiToName(minMidi);
  const maxNote = midiToName(maxMidi);
  const semitones = Math.max(1, maxMidi - minMidi);
  const tessLow = midiToName(minMidi + Math.min(2, Math.floor(semitones * 0.2)));
  const tessHigh = midiToName(maxMidi - Math.min(4, Math.floor(semitones * 0.3)));

  return {
    span: `${minNote} hingga ${maxNote} (${semitones} Semitone)`,
    tessitura: `Tessitura ${tessLow} hingga ${tessHigh}`,
    expansion: `Rentang ${semitones} Semitone`,
    percent: Math.min(100, Math.max(30, Math.round((semitones / 36) * 100)))
  };
});

// Real Bio-Acoustic Parameters Computation (16 Discrete LED Blocks Each)
const acousticParams = computed(() => {
  const reps = filteredReports.value;
  if (!reps || reps.length === 0) {
    return [
      { name: 'Akurasi Nada', sub: 'Deviasi F0 rata-rata', pct: 0, activeLeds: 0 },
      { name: 'Stabilitas Nada', sub: 'Bebas micro-jitter laring', pct: 0, activeLeds: 0 },
      { name: 'Kualitas Vibrato', sub: 'Modulasi frekuensi 5.8 Hz', pct: 0, activeLeds: 0 },
      { name: 'Kontrol Napas', sub: 'Dukungan tekanan subglotal', pct: 0, activeLeds: 0 },
      { name: 'Resonansi Vokal', sub: 'Keseimbangan harmonik F1-F2', pct: 0, activeLeds: 0 }
    ];
  }

  const avgPitchAcc = Number((reps.reduce((a, r) => a + (Number(r.pitch_accuracy) || 0), 0) / reps.length).toFixed(1));
  const avgStability = Number((reps.reduce((a, r) => a + (Number(r.stability) || 0), 0) / reps.length).toFixed(1));
  const avgVibrato = Number((reps.reduce((a, r) => a + (Number(r.vibrato) || 0), 0) / reps.length).toFixed(1));
  const avgBreath = Number((reps.reduce((a, r) => a + (Number(r.breath_support) || 0), 0) / reps.length).toFixed(1));
  const avgResonance = Number((reps.reduce((a, r) => a + (Number(r.resonance) || 0), 0) / reps.length).toFixed(1));

  return [
    {
      name: 'Akurasi Nada',
      sub: 'Deviasi F0 rata-rata',
      pct: avgPitchAcc,
      activeLeds: Math.min(16, Math.max(0, Math.round((avgPitchAcc / 100) * 16)))
    },
    {
      name: 'Stabilitas Nada',
      sub: 'Bebas micro-jitter laring',
      pct: avgStability,
      activeLeds: Math.min(16, Math.max(0, Math.round((avgStability / 100) * 16)))
    },
    {
      name: 'Kualitas Vibrato',
      sub: 'Modulasi frekuensi 5.8 Hz',
      pct: avgVibrato,
      activeLeds: Math.min(16, Math.max(0, Math.round((avgVibrato / 100) * 16)))
    },
    {
      name: 'Kontrol Napas',
      sub: 'Dukungan tekanan subglotal',
      pct: avgBreath,
      activeLeds: Math.min(16, Math.max(0, Math.round((avgBreath / 100) * 16)))
    },
    {
      name: 'Resonansi Vokal',
      sub: 'Keseimbangan harmonik F1-F2',
      pct: avgResonance,
      activeLeds: Math.min(16, Math.max(0, Math.round((avgResonance / 100) * 16)))
    }
  ];
});

// Real Trendline Data Points & Spline Path
const chartContainerRef = ref(null);
const chartWidth = ref(900);
const chartHeight = ref(250);
let chartResizeObserver = null;

const chartMetrics = computed(() => {
  const w = Math.max(240, chartWidth.value);
  const h = Math.max(80, chartHeight.value);
  const padLeft = 38;
  const padRight = 16;
  const padTop = h < 160 ? 14 : 22;
  const padBottom = h < 160 ? 10 : 18;
  const plotW = Math.max(100, w - padLeft - padRight);
  const plotH = Math.max(50, h - padTop - padBottom);
  const yForScore = (sc) => Math.round(padTop + ((100 - Math.max(30, Math.min(100, sc))) / 70) * plotH);
  return {
    w,
    h,
    padLeft,
    padRight,
    padTop,
    padBottom,
    plotW,
    plotH,
    y100: yForScore(100),
    y80: yForScore(80),
    y60: yForScore(60),
    y40: yForScore(40),
    yForScore,
  };
});

// Per-account sequential session numbering (1-based, independent of global DB primary key)
const sessionNumberMap = computed(() => {
  const ordered = [...userReports.value].sort((a, b) => {
    const ta = a.created_at ? new Date(a.created_at).getTime() : 0;
    const tb = b.created_at ? new Date(b.created_at).getTime() : 0;
    return ta !== tb ? ta - tb : (a.id || 0) - (b.id || 0);
  });
  const map = new Map();
  ordered.forEach((rep, idx) => {
    map.set(rep.id, String(idx + 1).padStart(2, '0'));
  });
  return map;
});

const chartData = computed(() => {
  const reps = [...filteredReports.value].sort((a, b) => new Date(a.created_at) - new Date(b.created_at));
  const n = reps.length;
  if (n === 0) return [];

  const baselineScore = Math.round(Number(reps[0].overall_score ?? 0));
  const m = chartMetrics.value;

  return reps.map((rep, idx) => {
    const d = rep.created_at ? new Date(rep.created_at) : new Date();
    const dateLabel = d.toLocaleDateString('id-ID', { day: '2-digit', month: 'short' });
    const timeLabel = d.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' });
    const score = Math.round(Number(rep.overall_score ?? 0));
    const pitchAcc = (Number(rep.pitch_accuracy) || 0).toFixed(1) + '%';
    const delta = score - baselineScore;
    const deltaText = idx === 0 
      ? 'Baseline Rekaman Awal' 
      : (delta >= 0 ? `Peningkatan +${delta} Poin vs Baseline` : `Penurunan ${delta} Poin vs Baseline`);

    const x = n === 1
      ? Math.round(m.padLeft + m.plotW / 2)
      : Math.round(m.padLeft + (idx / (n - 1)) * m.plotW);
    const y = m.yForScore(score);

    return {
      id: rep.id,
      label: `${dateLabel} ${timeLabel}`,
      shortDate: dateLabel,
      time: timeLabel,
      session: `Sesi #${sessionNumberMap.value.get(rep.id) || String(idx + 1).padStart(2, '0')}`,
      score,
      pitchAcc,
      deltaText,
      x,
      y
    };
  });
});

const hoveredPoint = ref(null);

const activeTooltipPoint = computed(() => {
  if (hoveredPoint.value) return hoveredPoint.value;
  if (chartData.value.length > 0) return chartData.value[chartData.value.length - 1];
  return null;
});

const splinePath = computed(() => {
  const pts = chartData.value;
  if (!pts || pts.length < 2) return '';
  let d = `M ${pts[0].x} ${pts[0].y}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i];
    const p1 = pts[i + 1];
    const cpx = (p0.x + p1.x) / 2;
    d += ` C ${cpx} ${p0.y}, ${cpx} ${p1.y}, ${p1.x} ${p1.y}`;
  }
  return d;
});

const areaPath = computed(() => {
  const pts = chartData.value;
  if (!pts || pts.length < 2) return '';
  const first = pts[0];
  const last = pts[pts.length - 1];
  const bottomY = chartMetrics.value.h - 4;
  return `${splinePath.value} L ${last.x} ${bottomY} L ${first.x} ${bottomY} Z`;
});

// Real Session Ledger Rows
const sessionsLedger = computed(() => {
  const reps = [...filteredReports.value].sort((a, b) => (b.id || 0) - (a.id || 0));
  return reps.map(item => {
    const d = item.created_at ? new Date(item.created_at) : new Date();
    const dateFormatted = d.toLocaleDateString('id-ID', {
      day: '2-digit',
      month: 'short',
      year: 'numeric'
    }) + ' ' + d.toLocaleTimeString('id-ID', {
      hour: '2-digit',
      minute: '2-digit'
    });
    const durSec = Math.round(Number(item.duration_seconds ?? 0));
    const m = Math.floor(durSec / 60).toString().padStart(2, '0');
    const s = (durSec % 60).toString().padStart(2, '0');
    const sc = Math.round(Number(item.overall_score ?? 0));
    const pAcc = (Number(item.pitch_accuracy) || 0).toFixed(1) + '%';
    const bCtrl = (Number(item.breath_support) || 0).toFixed(1) + '%';

    return {
      id: item.id,
      date: dateFormatted,
      moduleBadge: `Sesi #${sessionNumberMap.value.get(item.id) || '01'}`,
      moduleTitle: item.song_title || 'Sesi Vokal Studio',
      duration: `${m}:${s}`,
      pitchAcc: pAcc,
      breathCtrl: bCtrl,
      score: sc
    };
  });
});

// Modals State
const showCompareModal = ref(false);
const compareSessionA = ref(null);
const compareSessionB = ref(null);
const showReportModal = ref(false);
const activeReportSession = ref(null);
const showClearModal = ref(false);
const isDeleting = ref(false);
const showCatalogModal = ref(false);
const showDrillDetailModal = ref(false);
const activeCatalogDrill = ref(null);
const catalogSystemConfig = ref(null);
const catalogUserSummary = ref(null);
const syncError = ref(false);
const syncErrorMessage = ref('');
const isRetryingSync = ref(false);
const localCachedTakes = ref(0);
const streakStats = ref(null);
const showMilestoneModal = ref(false);

const totalRecordedSeconds = computed(() => {
  return userReports.value.reduce((acc, r) => acc + (Number(r.duration_seconds) || 0), 0);
});

function openComparison(session) {
  // Baseline is the older session (Session A), Evaluasi is the newer session (Session B)
  const allSorted = [...sessionsLedger.value].sort((a, b) => (a.id || 0) - (b.id || 0));
  const other = allSorted.find(s => s.id !== session.id) || session;
  if ((session.id || 0) >= (other.id || 0)) {
    compareSessionA.value = other; // older = Baseline
    compareSessionB.value = session; // newer = Evaluasi
  } else {
    compareSessionA.value = session;
    compareSessionB.value = other;
  }
  showCompareModal.value = true;
}

function handleViewReport(sessionId) {
  const target = userReports.value.find(r => r.id === sessionId);
  if (target) {
    activeReportSession.value = target;
    showReportModal.value = true;
  } else {
    router.push(`/report?session_id=${sessionId}`);
  }
}

function handleCompareFromModal(rep) {
  showReportModal.value = false;
  // Baseline is older session (A), rep is newer session (B)
  const all = [...userReports.value].sort((a, b) => (a.id || 0) - (b.id || 0));
  const other = all.find(s => s.id !== rep?.id) || rep;
  const aId = (rep?.id || 0) >= (other?.id || 0) ? other?.id : rep?.id;
  const bId = (rep?.id || 0) >= (other?.id || 0) ? rep?.id : other?.id;
  router.push({ path: '/comparison', query: { a: aId, b: bId } });
}

function handleReloadStudioFromModal(rep) {
  showReportModal.value = false;
  router.push({
    path: '/studio',
    query: { module: rep?.song_title || '', session_id: rep?.id },
  });
}

function handleSelectDrillFromCatalog({ drill, systemConfig, userSummary }) {
  showCatalogModal.value = false;
  activeCatalogDrill.value = drill;
  catalogSystemConfig.value = systemConfig;
  catalogUserSummary.value = userSummary;
  showDrillDetailModal.value = true;
}

function handleBackToCatalog() {
  showDrillDetailModal.value = false;
  showCatalogModal.value = true;
}

function handleStartDrillFromModal(drill) {
  showDrillDetailModal.value = false;
  router.push({
    path: '/studio',
    query: { drill: drill.id, autostart: '1' },
  });
}

async function confirmClearHistory() {
  if (isDeleting.value) return;
  isDeleting.value = true;
  try {
    try {
      await api.deleteReports();
    } catch (e1) {
      console.warn('[VocalSense] /reports delete failed, trying /reports/history:', e1);
      await api.deleteReportsHistory();
    }
    localStorage.removeItem('vs_takes');
    await clearAllAudioTakes();
    userReports.value = [];
    localCachedTakes.value = 0;
    showClearModal.value = false;
    await loadData();
  } catch (err) {
    console.error('[VocalSense] Clear history error:', err);
    alert('Gagal mengosongkan riwayat: ' + (err.message || 'Error server'));
  } finally {
    isDeleting.value = false;
  }
}

function withTimeout(promise, ms = 5000) {
  return Promise.race([
    promise,
    new Promise((_, reject) =>
      setTimeout(() => reject(new Error(`Server tidak merespons dalam batas waktu ${ms} ms.`)), ms)
    ),
  ]);
}

async function loadData() {
  isLoading.value = true;
  isRetryingSync.value = true;
  syncError.value = false;
  syncErrorMessage.value = '';
  try {
    const data = await withTimeout(api.getReports(), 5000);
    if (Array.isArray(data)) {
      userReports.value = data;
      const qReportId = parseInt(route.query.report_id, 10);
      if (qReportId && userReports.value.some(r => r.id === qReportId)) {
        handleViewReport(qReportId);
      }
    }
    const [profRes, streakRes] = await Promise.allSettled([
      api.getProfile(),
      api.getStreak(),
    ]);
    if (profRes.status === 'fulfilled' && profRes.value) {
      userProfile.value = profRes.value.profile || profRes.value;
    }
    if (streakRes.status === 'fulfilled' && streakRes.value) {
      streakStats.value = streakRes.value;
    }
    if (route.query.catalog === '1') {
      showCatalogModal.value = true;
    } else if (route.query.milestone === '1') {
      showMilestoneModal.value = true;
    } else if (route.query.drill) {
      try {
        const cat = await api.getDrillsCatalog();
        const matched = cat?.drills?.find(d => d.id === String(route.query.drill));
        if (matched) {
          activeCatalogDrill.value = matched;
          catalogSystemConfig.value = cat.system_config || null;
          catalogUserSummary.value = cat.user_summary || null;
          showDrillDetailModal.value = true;
        }
      } catch {}
    }
  } catch (err) {
    console.warn('[VocalSense] Error fetching reports:', err);
    syncError.value = true;
    syncErrorMessage.value = err?.message || 'Koneksi ke server database vokal terputus.';
    localCachedTakes.value = await getLocalTakesCount();
  } finally {
    isLoading.value = false;
    isRetryingSync.value = false;
  }
}

function handleNetworkOnline() {
  if (syncError.value) {
    loadData();
  }
}

const updateChartSize = () => {
  if (chartContainerRef.value) {
    const rect = chartContainerRef.value.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      chartWidth.value = Math.round(rect.width);
      chartHeight.value = Math.round(rect.height);
    }
  }
};

watch(chartContainerRef, (el) => {
  if (chartResizeObserver) {
    chartResizeObserver.disconnect();
    chartResizeObserver = null;
  }
  if (el) {
    updateChartSize();
    if (typeof ResizeObserver !== 'undefined') {
      chartResizeObserver = new ResizeObserver(updateChartSize);
      chartResizeObserver.observe(el);
    }
  }
});

onMounted(() => {
  storedUser.value = getStoredUser();
  window.addEventListener('auth-change', syncAuth);
  window.addEventListener('storage', syncAuth);
  loadData();
  window.addEventListener('click', handleGlobalClick);
  window.addEventListener('online', handleNetworkOnline);
  window.addEventListener('resize', updateChartSize);
});

onUnmounted(() => {
  window.removeEventListener('auth-change', syncAuth);
  window.removeEventListener('storage', syncAuth);
  window.removeEventListener('click', handleGlobalClick);
  window.removeEventListener('online', handleNetworkOnline);
  window.removeEventListener('resize', updateChartSize);
  if (chartResizeObserver) {
    chartResizeObserver.disconnect();
    chartResizeObserver = null;
  }
});
</script>

<template>
  <div class="min-h-screen lg:h-screen lg:max-h-screen bg-[#0F0F0F] text-white font-['Poppins',sans-serif] flex flex-col p-4 sm:p-6 select-none overflow-y-auto lg:overflow-hidden relative selection:bg-[#D5FF40] selection:text-[#0F0F0F]">
    
    <!-- Screen_Body (FigCraft Exact: 1440x960, padding [24, 32], gap 16) -->
    <div class="w-full flex-1 flex flex-col gap-4 min-h-0 overflow-visible lg:overflow-hidden">
      
      <!-- ======================================================== -->
      <!-- 1. Nav_Bar: FigCraft Exact (1376x48, fill #191917, stroke #282824) -->
      <!-- ======================================================== -->
      <header class="w-full h-[48px] bg-[#191917] border border-[#282824] rounded-[8px] px-2.5 sm:px-4 flex items-center justify-between gap-2 shrink-0 shadow-sm z-30">
        <!-- Left: btn_menu + brand -->
        <div class="flex items-center gap-2 sm:gap-3 min-w-0">
          <!-- btn_menu (32x32, fill #131313, stroke #282824) -->
          <button
            type="button"
            class="w-8 h-8 rounded-[6px] bg-[#131313] border border-[#282824] hover:border-[#3E520A] hover:text-[#D5FF40] flex items-center justify-center text-white transition-colors cursor-pointer shrink-0"
            @click="isNavOpen = !isNavOpen"
            title="Menu Navigasi VocalSense"
          >
            <span class="material-symbols-rounded text-[18px]">menu</span>
          </button>

          <div class="flex items-center gap-2 min-w-0">
            <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
            <span class="font-semibold text-xs sm:text-sm text-white whitespace-nowrap shrink-0">VocalSense AI</span>
            <span class="hidden sm:inline text-[#52525B] text-xs shrink-0">/</span>
            <span class="text-[13px] font-normal text-[#C0C2B8] hidden sm:inline truncate">Analitik Vokal dan Riwayat Progres</span>
          </div>
        </div>

        <!-- Right: tag + btn_studio + avatar -->
        <div class="flex items-center gap-1.5 sm:gap-3 shrink-0">
          <!-- tag: Telemetri Cloud Aktif (147x26, fill #1F2818, stroke #2E3D1E, text #D5FF40) -->
          <div class="h-[26px] px-2.5 rounded-[4px] bg-[#1F2818] border border-[#2E3D1E] items-center gap-1.5 hidden lg:flex whitespace-nowrap">
            <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40]"></span>
            <span class="text-[10.5px] font-medium text-[#D5FF40]">Telemetri Cloud Aktif</span>
          </div>

          <!-- btn_catalog: Katalog Latihan Solfeggio (Screen 07) -->
          <button
            type="button"
            data-testid="analytics-open-catalog-btn"
            @click="showCatalogModal = true"
            title="Katalog Latihan Solfeggio"
            class="h-[34px] px-2.5 sm:px-3 rounded-[6px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40] hover:text-[#D5FF40] text-[#E4E4E7] text-[11px] font-semibold flex items-center gap-1.5 whitespace-nowrap shrink-0 transition-colors cursor-pointer"
          >
            <span class="material-symbols-rounded text-[16px] sm:hidden">library_music</span>
            <span class="hidden sm:inline">Katalog Latihan</span>
          </button>

          <!-- btn_studio: Mulai Sesi Baru (137x34, fill #D5FF40, text #191917) -->
          <router-link
            to="/studio"
            class="h-[34px] px-2.5 sm:px-3.5 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[11px] font-bold flex items-center gap-1.5 sm:gap-2 whitespace-nowrap shrink-0 transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-95"
          >
            <span class="sm:hidden">Studio</span>
            <span class="hidden sm:inline">Mulai Sesi Baru</span>
            <span class="material-symbols-rounded text-[14px]">arrow_forward</span>
          </router-link>

          <!-- avatar: rounded-full (matching Studio) -->
          <router-link
            v-if="isLoggedIn"
            to="/profile"
            class="w-8 h-8 rounded-full bg-[#282824] border border-[#3F3F3E] hover:border-[#D5FF40] flex items-center justify-center text-[10.5px] font-bold text-[#D5FF40] transition-colors cursor-pointer overflow-hidden shadow-sm"
            :title="`Profil: ${currentUserName} (${currentUserTier})`"
          >
            <UserAvatar :src="currentUserAvatar" :alt="currentUserName || 'Vokalis'" :initials="currentUserInitials" img-class="w-full h-full object-cover rounded-full" />
          </router-link>
          <router-link
            v-else
            to="/login"
            class="h-[32px] px-3 rounded-[6px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40] text-xs font-semibold text-[#D5FF40] flex items-center justify-center"
          >
            Masuk
          </router-link>
        </div>
      </header>

      <!-- ======================================================== -->
      <!-- STATE A: SCREEN_11_ERROR_STATE (FigCraft Node 8590129810) -->
      <!-- ======================================================== -->
      <template v-if="syncError">
        <section
          data-testid="analytics-error-state"
          class="flex-1 min-h-0 w-full flex items-center justify-center"
        >
          <div
            data-testid="error-report-card"
            class="w-[640px] max-w-full rounded-[16px] bg-[#191917] border border-[#282824] px-[36px] py-[32px] shadow-[0_16px_40px_rgba(0,0,0,0.55)] flex flex-col gap-[18px]"
          >
            <!-- Hdr_Row -->
            <div class="flex items-center gap-[14px]">
              <div class="w-[42px] h-[42px] rounded-[8px] bg-[#131313] border border-[#282824] flex items-center justify-center shrink-0">
                <span class="material-symbols-rounded text-white text-[20px]">error</span>
              </div>
              <div class="flex flex-col gap-[2px]">
                <h2 class="text-[16px] font-semibold text-white tracking-tight leading-[24px]">
                  Gagal Menyinkronkan Data Cloud
                </h2>
                <p class="text-[11.5px] text-[#A1A1AA] leading-[17px]">
                  Koneksi ke server database vokal terputus
                </p>
              </div>
            </div>

            <div class="w-full h-[1px] bg-[#282824]"></div>

            <p class="text-[11.5px] text-[#C0C2B8] leading-[17px]">
              Server tidak merespons dalam batas waktu 5000 ms. Data sesi lokal Anda tetap aman tersimpan di cache IndexedDB peramban lokal<template v-if="localCachedTakes > 0"> ({{ localCachedTakes }} rekaman lokal tersimpan)</template>.
            </p>

            <div class="flex flex-col gap-[8px] text-[10.5px] text-white leading-[16px]">
              <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Data Lokal Terlindungi: Riwayat audio sesi terakhir tersimpan aman di disk lokal</span></div>
              <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Otomatis Retry: Sistem akan mencoba re-koneksi otomatis saat jaringan pulih</span></div>
              <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Mode Latihan Offline: Anda tetap dapat berlatih vokal tanpa sinkronisasi cloud</span></div>
            </div>

            <button
              type="button"
              data-testid="error-retry-sync-btn"
              :disabled="isRetryingSync"
              @click="loadData"
              class="h-[44px] px-[20px] rounded-[10px] bg-[#D5FF40] hover:bg-[#c6f030] disabled:opacity-60 text-[#191917] text-[13px] font-semibold inline-flex items-center justify-center gap-[8px] cursor-pointer transition-[background-color,border-color,color,transform] active:scale-[0.98] self-start"
            >
              <span>{{ isRetryingSync ? 'Menyinkronkan...' : 'Coba Sinkronkan Ulang Sekarang' }}</span>
              <span
                class="material-symbols-rounded text-[15px] text-[#191917]"
                :class="{ 'animate-spin': isRetryingSync }"
              >refresh</span>
            </button>
          </div>
        </section>

        <!-- Bottom_Status_Bar -->
        <footer
          data-testid="error-bottom-status-bar"
          class="h-[32px] px-[4px] flex items-center justify-between text-[10px] text-[#A1A1AA] shrink-0"
        >
          <div class="flex items-center gap-[6px]">
            <span class="w-[5px] h-[5px] rounded-full bg-[#D5FF40]"></span>
            <span>Mode Cadangan Offline Aktif</span>
          </div>
          <span>Status Jaringan: Menunggu Respon Server Cloud</span>
        </footer>
      </template>

      <!-- ======================================================== -->
      <!-- STATE B: SCREEN_10_EMPTY_STATE (FigCraft Node 8590129764) -->
      <!-- ======================================================== -->
      <template v-else-if="!isLoading && userReports.length === 0">
        <section
          data-testid="analytics-empty-state"
          class="flex-1 min-h-0 w-full flex items-center justify-center"
        >
          <div
            data-testid="empty-report-card"
            class="w-[640px] max-w-full rounded-[16px] bg-[#191917] border border-[#282824] px-[36px] py-[32px] shadow-[0_16px_40px_rgba(0,0,0,0.55)] flex flex-col gap-[18px]"
          >
            <!-- Hdr_Row -->
            <div class="flex items-center gap-[14px]">
              <div class="w-[42px] h-[42px] rounded-[8px] bg-[#131313] border border-[#282824] flex items-center justify-center shrink-0">
                <span class="material-symbols-rounded text-[#D5FF40] text-[20px]">graphic_eq</span>
              </div>
              <div class="flex flex-col gap-[2px]">
                <h2 class="text-[16px] font-semibold text-white tracking-tight leading-[24px]">
                  Studio Rekam Siap Digunakan
                </h2>
                <p class="text-[11.5px] text-[#A1A1AA] leading-[17px]">
                  Belum ada rekaman sesi vokal aktif untuk dievaluasi
                </p>
              </div>
            </div>

            <div class="w-full h-[1px] bg-[#282824]"></div>

            <p class="text-[11.5px] text-[#C0C2B8] leading-[17px]">
              Selesaikan rekaman vokal pertama Anda di Studio Rekam untuk melihat grafik perkembangan dan riwayat latihan Anda.
            </p>

            <div class="flex flex-col gap-[8px] text-[10.5px] text-white leading-[16px]">
              <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Pelacakan akurasi nada dan kestabilan suara secara real-time</span></div>
              <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Grafik tren perkembangan intonasi dari waktu ke waktu</span></div>
              <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Arsip rekaman vokal dan laporan evaluasi personal</span></div>
            </div>

            <router-link
              to="/studio"
              data-testid="empty-start-studio-btn"
              class="h-[44px] px-[20px] rounded-[10px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[13px] font-semibold inline-flex items-center justify-center gap-[8px] transition-[background-color,border-color,color,transform] active:scale-[0.98] self-start"
            >
              <span>Mulai Rekam di Studio</span>
              <span class="material-symbols-rounded text-[14px] text-[#191917]">arrow_forward</span>
            </router-link>
          </div>
        </section>

        <!-- Bottom_Status_Bar -->
        <footer
          data-testid="empty-bottom-status-bar"
          class="h-[32px] px-[4px] flex items-center justify-between text-[10px] text-[#A1A1AA] shrink-0"
        >
          <div class="flex items-center gap-[6px]">
            <span class="w-[5px] h-[5px] rounded-full bg-[#D5FF40]"></span>
            <span>Rapor Terverifikasi dan Tersimpan di Cloud</span>
          </div>
          <span>Mesin Analisis: DSP Pitch Engine (Standar Konservatori)</span>
        </footer>
      </template>

      <!-- ======================================================== -->
      <!-- STATE C: POPULATED ANALYTICS DASHBOARD                   -->
      <!-- ======================================================== -->
      <template v-else>
      <!-- ======================================================== -->
      <!-- 2. Hero_Row: Responsive Stack on Mobile/Tablet, Cardless Row on Desktop -->
      <!-- ======================================================== -->
      <section class="w-full lg:h-[78px] shrink-0 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-2.5 lg:gap-0">
        
        <!-- KPI_Score (450x78) -->
        <div class="flex-1 lg:h-full flex flex-col justify-between gap-1.5 lg:gap-0 p-3 lg:py-1 lg:px-0 lg:pr-6 rounded-[8px] lg:rounded-none bg-[#141413] lg:bg-transparent border border-[#282824] lg:border-0">
          <div class="flex items-center justify-between gap-2 text-[11px]">
            <span class="text-[#A1A1AA] font-medium">Rata-rata Skor Konservatori</span>
            <span class="text-[#D5FF40] font-semibold whitespace-nowrap shrink-0">{{ vocalFachType }}</span>
          </div>
          <div class="flex flex-wrap items-baseline gap-x-2.5 gap-y-0.5">
            <span class="text-[32px] sm:text-[38px] font-bold text-[#D5FF40] leading-none tracking-tight">
              {{ avgConservatoryScore > 0 ? avgConservatoryScore : '—' }}
            </span>
            <span class="text-[11px] text-[#A1A1AA]">
              dari 100 (akumulasi {{ totalSessionsCount }} sesi vokal)
            </span>
          </div>
        </div>

        <!-- div_1: 1x52 Hairline (#282824) -->
        <div class="w-[1px] h-[52px] bg-[#282824] shrink-0 mx-2 hidden lg:block"></div>

        <!-- KPI_Range (474x78) - Navigates to Screen_04 Peta Register Vokal -->
        <router-link
          to="/vocal-range"
          class="flex-[1.1] lg:h-full flex flex-col justify-between gap-1 lg:gap-0 p-3 lg:py-1 lg:px-6 rounded-[8px] lg:rounded-[6px] bg-[#141413] lg:bg-transparent border border-[#282824] lg:border-0 hover:bg-[#1f2818]/30 transition-colors cursor-pointer group"
          title="Buka Peta Register Vokal dan Analisis Rentang Nada"
        >
          <div class="flex items-center justify-between gap-2 text-[11px]">
            <span class="text-[#A1A1AA] group-hover:text-white font-medium transition-colors flex items-center gap-1.5 min-w-0">
              <span class="truncate">Pertumbuhan Rentang Vokal</span>
              <span class="material-symbols-rounded text-[14px] opacity-0 group-hover:opacity-100 transition-opacity text-[#D5FF40] shrink-0">arrow_forward</span>
            </span>
            <span class="text-[#D5FF40] font-semibold whitespace-nowrap shrink-0">{{ rangeInfo.expansion }}</span>
          </div>
          <div class="flex items-baseline justify-between gap-2 mt-0.5">
            <span class="text-[14px] sm:text-[15px] font-semibold text-white truncate group-hover:text-[#D5FF40] transition-colors">
              {{ rangeInfo.span }}
            </span>
            <span class="text-[10.5px] text-[#A1A1AA] shrink-0">
              {{ rangeInfo.tessitura }}
            </span>
          </div>
          <!-- r_bar: 426x4 bar (fill #131313, bar #D5FF40) -->
          <div class="w-full h-[4px] bg-[#131313] rounded-full overflow-hidden mt-1">
            <div
              class="h-full bg-[#D5FF40] rounded-full transition-[width,left,transform,background-color,border-color] duration-500"
              :style="{ width: `${rangeInfo.percent}%` }"
            ></div>
          </div>
        </router-link>

        <!-- div_2: 1x52 Hairline (#282824) -->
        <div class="w-[1px] h-[52px] bg-[#282824] shrink-0 mx-2 hidden lg:block"></div>

        <!-- KPI_Streak (450x78) - Opens Screen_09_Milestone_Celebration -->
        <button
          type="button"
          data-testid="kpi-streak-trigger"
          @click="showMilestoneModal = true"
          class="flex-1 lg:h-full flex flex-col justify-between gap-1.5 lg:gap-0 p-3 lg:py-1 lg:px-0 lg:pl-6 text-left rounded-[8px] lg:rounded-[6px] bg-[#141413] lg:bg-transparent border border-[#282824] lg:border-0 hover:bg-[#1f2818]/30 transition-colors cursor-pointer group"
          title="Lihat Pencapaian Konsistensi dan Hadiah Harian"
        >
          <div class="flex items-center justify-between text-[11px] w-full">
            <span class="text-[#A1A1AA] group-hover:text-white font-medium transition-colors">Konsistensi Latihan</span>
            <span class="material-symbols-rounded text-[#D5FF40] text-[16px]">local_fire_department</span>
          </div>
          <div class="flex flex-wrap items-baseline gap-x-2.5 gap-y-0.5">
            <span class="text-[26px] sm:text-[32px] font-bold text-white leading-none tracking-tight group-hover:text-[#D5FF40] transition-colors">
              {{ practiceStreakDays }} Hari
            </span>
            <span class="text-[11px] text-[#A1A1AA]">
              {{ streakSubtext }}
            </span>
          </div>
        </button>

      </section>

      <!-- hero_divider: Horizontal Hairline (1376x1, fill #282824) -->
      <div class="w-full h-[1px] bg-[#282824] shrink-0"></div>

      <!-- ======================================================== -->
      <!-- 3. Workstage_Row: FigCraft Exact (1376x345, gap 24)      -->
      <!-- ======================================================== -->
      <section class="w-full flex-1 flex flex-col xl:flex-row items-stretch gap-6 min-h-0 overflow-visible xl:overflow-hidden">
        
        <!-- Left: Trend_Chart_Area (867x345, Cardless Outer, Curve_Canvas is the Card) -->
        <div class="flex-[1.9] flex flex-col justify-between min-h-0 overflow-visible xl:overflow-hidden">
          <!-- Head (867x40) -->
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-2 shrink-0">
            <div class="flex flex-col min-w-0">
              <h2 class="text-[13.5px] font-semibold text-white">Kurva Tren Perkembangan Sesi Latihan</h2>
              <p class="text-[10px] text-[#A1A1AA]">Evolusi skor total dan akurasi intonasi vokal per rekaman realtime</p>
            </div>

            <div class="flex items-center justify-between sm:justify-end gap-3 shrink-0">
              <!-- leg: Skor Total Sesi -->
              <div class="flex items-center gap-1.5 text-[10.5px] text-[#D5FF40]">
                <span class="w-[7px] h-[7px] bg-[#D5FF40] rounded-[1px]"></span>
                <span>Skor Total Sesi</span>
              </div>

              <!-- btn_flt: Time Filter Button (Screen_02 FigCraft) -->
              <div class="relative filter-dropdown-wrapper">
                <button
                  type="button"
                  @click="isFilterDropdownOpen = !isFilterDropdownOpen"
                  class="h-[30px] px-3 rounded-[5px] bg-[#131313] border border-[#282824] hover:border-[#3E520A] text-white text-[10.5px] font-semibold flex items-center gap-2 cursor-pointer transition-colors"
                  :class="{ 'border-[#D5FF40] text-[#D5FF40]': isFilterDropdownOpen }"
                >
                  <span>{{ filterDays }}</span>
                  <span
                    class="material-symbols-rounded text-[14px] transition-transform duration-200"
                    :class="{ 'rotate-180': isFilterDropdownOpen }"
                  >expand_more</span>
                </button>

                <!-- Screen_02 Filter Dropdown Popover -->
                <div
                  v-if="isFilterDropdownOpen"
                  class="absolute right-0 top-[36px] z-50 w-[170px] bg-[#191917] border border-[#282824] rounded-[6px] shadow-2xl p-1 flex flex-col gap-0.5 animate-in fade-in duration-100"
                >
                  <button
                    v-for="opt in filterOptions"
                    :key="opt.label"
                    type="button"
                    @click="selectFilter(opt.label)"
                    class="px-2.5 py-1.5 rounded-[4px] text-[10.5px] flex items-center justify-between text-left cursor-pointer transition-colors"
                    :class="filterDays === opt.label 
                      ? 'bg-[#1F2818] border border-[#2E3D1E] text-[#D5FF40] font-semibold' 
                      : 'text-[#C0C2B8] hover:bg-[#131313] hover:text-white'"
                  >
                    <span>{{ opt.label }}</span>
                    <span v-if="filterDays === opt.label" class="material-symbols-rounded text-[#D5FF40] text-[14px]">check</span>
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- Curve_Canvas: The Card (867x275, fill #191917, stroke #282824) -->
          <div class="relative w-full h-[240px] sm:h-[280px] xl:h-auto xl:flex-1 xl:min-h-0 bg-[#191917] border border-[#282824] rounded-[6px] p-3 flex flex-col justify-between gap-1.5 overflow-hidden shadow-inner">
            <div ref="chartContainerRef" class="relative flex-1 min-h-0 w-full">
              <svg
                v-if="chartData.length > 0"
                class="w-full h-full block"
                :viewBox="`0 0 ${chartMetrics.w} ${chartMetrics.h}`"
              >
                <!-- Y-Axis Grid Lines & Labels -->
                <g stroke="#232320" stroke-width="1">
                  <line :x1="chartMetrics.padLeft" :y1="chartMetrics.y100" :x2="chartMetrics.w - chartMetrics.padRight" :y2="chartMetrics.y100" stroke-dasharray="3,3" />
                  <line :x1="chartMetrics.padLeft" :y1="chartMetrics.y80" :x2="chartMetrics.w - chartMetrics.padRight" :y2="chartMetrics.y80" stroke-dasharray="3,3" />
                  <line :x1="chartMetrics.padLeft" :y1="chartMetrics.y60" :x2="chartMetrics.w - chartMetrics.padRight" :y2="chartMetrics.y60" stroke-dasharray="3,3" />
                  <line :x1="chartMetrics.padLeft" :y1="chartMetrics.y40" :x2="chartMetrics.w - chartMetrics.padRight" :y2="chartMetrics.y40" stroke-dasharray="3,3" />
                </g>

                <g fill="#A1A1AA" font-size="10.5" font-family="'Poppins', sans-serif">
                  <text x="6" :y="chartMetrics.y100 + 4">100</text>
                  <text x="12" :y="chartMetrics.y80 + 4">80</text>
                  <text x="12" :y="chartMetrics.y60 + 4">60</text>
                  <text x="12" :y="chartMetrics.y40 + 4">40</text>
                </g>

                <!-- Target Benchmark Line: Standar Konservatori 80 -->
                <line :x1="chartMetrics.padLeft" :y1="chartMetrics.y80" :x2="chartMetrics.w - chartMetrics.padRight" :y2="chartMetrics.y80" stroke="#2E3D1E" stroke-width="1.5" stroke-dasharray="6,4" />
                <text :x="chartMetrics.w - chartMetrics.padRight" :y="chartMetrics.y80 - 6" text-anchor="end" fill="#C0C2B8" font-size="10" font-family="'Poppins', sans-serif">Standar Konservatori 80</text>

                <!-- Gradient & Curve Path -->
                <defs>
                  <linearGradient id="chartGradient" x1="0%" y1="0%" x2="0%" y2="100%">
                    <stop offset="0%" stop-color="#D5FF40" stop-opacity="0.18" />
                    <stop offset="100%" stop-color="#D5FF40" stop-opacity="0.0" />
                  </linearGradient>
                </defs>

                <path v-if="areaPath" :d="areaPath" fill="url(#chartGradient)" />
                <path v-if="splinePath" :d="splinePath" fill="none" stroke="#D5FF40" stroke-width="2.5" stroke-linecap="round" />

                <!-- Interactive Data Points -->
                <g v-for="pt in chartData" :key="pt.id">
                  <circle
                    :cx="pt.x"
                    :cy="pt.y"
                    r="5"
                    fill="#D5FF40"
                    class="cursor-pointer"
                    @mouseenter="hoveredPoint = pt"
                  />
                  <circle
                    v-if="activeTooltipPoint && activeTooltipPoint.id === pt.id"
                    :cx="pt.x"
                    :cy="pt.y"
                    r="9"
                    fill="none"
                    stroke="#D5FF40"
                    stroke-width="1.5"
                  />
                </g>
              </svg>

              <!-- Empty Canvas Message -->
              <div v-else class="h-full flex flex-col items-center justify-center text-center p-4 text-[#A1A1AA] space-y-1">
                <span class="text-xs">Belum ada riwayat sesi vokal untuk membuat kurva tren.</span>
                <router-link to="/studio" class="text-xs text-[#D5FF40] font-semibold hover:underline">
                  Mulai Sesi Rekaman Pertama →
                </router-link>
              </div>

              <!-- Active_Tooltip: Pixel-accurate & clamped inside canvas bounds -->
              <div
                v-if="activeTooltipPoint && chartData.length > 0"
                class="absolute z-20 w-[180px] bg-[#191917] border border-[#D5FF40] rounded-[6px] px-3 py-2 shadow-2xl pointer-events-none transform -translate-x-1/2 -translate-y-full transition-[left,top] duration-150"
                :style="{
                  left: `${Math.min(chartMetrics.w - 96, Math.max(96, activeTooltipPoint.x))}px`,
                  top: `${Math.min(chartMetrics.h - 4, Math.max(62, activeTooltipPoint.y - 12))}px`
                }"
              >
                <div class="text-[10px] font-semibold text-[#D5FF40] truncate">
                  {{ activeTooltipPoint.session }} ({{ activeTooltipPoint.label }})
                </div>
                <div class="text-[11.5px] font-bold text-white leading-tight mt-0.5">
                  Skor <span class="font-mono tabular-nums">{{ activeTooltipPoint.score }}</span>, akurasi <span class="font-mono tabular-nums">{{ activeTooltipPoint.pitchAcc }}</span>
                </div>
                <div class="text-[9.5px] text-[#C0C2B8] mt-0.5 font-medium truncate">
                  {{ activeTooltipPoint.deltaText }}
                </div>
              </div>
            </div>

            <!-- X-Axis Real Date Labels -->
            <div v-if="chartData.length > 0" class="flex justify-between gap-2 text-[10px] text-[#A1A1AA] font-normal pt-1.5 border-t border-[#282824]/60 px-4 sm:px-8 shrink-0 overflow-hidden">
              <span v-for="(pt, idx) in chartData" :key="pt.id" v-show="chartData.length <= 8 || idx === 0 || idx === chartData.length - 1 || idx % Math.ceil(chartData.length / 7) === 0" class="whitespace-nowrap">{{ pt.shortDate }}</span>
            </div>
          </div>
        </div>

        <!-- stage_div: 1x345 Vertical Divider (#282824) -->
        <div class="hidden xl:block w-[1px] bg-[#282824] self-stretch shrink-0"></div>

        <!-- Right: Pillars_Area (460x345, Cardless Outer) -->
        <div class="flex-1 flex flex-col justify-between min-h-0 py-0.5 overflow-hidden">
          <!-- ptop -->
          <div class="flex flex-col gap-0.5 pb-2 border-b border-[#282824] shrink-0">
            <h3 class="text-[13.5px] font-semibold text-white">Parameter Akustik Bio-Vokal</h3>
            <p class="text-[10px] text-[#A1A1AA]">Rata-rata {{ totalSessionsCount }} Sesi Rekaman Realtime</p>
          </div>

          <!-- plist: 5 Discrete 16-LED Rows -->
          <div class="flex-1 flex flex-col justify-around py-2">
            <div
              v-for="param in acousticParams"
              :key="param.name"
              class="flex flex-col gap-1.5"
            >
              <div class="flex items-center justify-between text-[11px]">
                <div class="flex items-center gap-1.5">
                  <span class="font-medium text-white">{{ param.name }}</span>
                  <span class="text-[10px] text-[#A1A1AA]">({{ param.sub }})</span>
                </div>
                <span class="font-semibold text-[#D5FF40]">{{ param.pct }}%</span>
              </div>

              <!-- Segmented LED Bar Indicator (16 discrete blocks) -->
              <div class="flex items-center gap-[3px] w-full h-[5px]">
                <div
                  v-for="seg in 16"
                  :key="seg"
                  class="flex-1 h-full rounded-[1px] transition-colors"
                  :class="seg <= param.activeLeds ? 'bg-[#D5FF40]' : 'bg-[#131313] border border-[#282824]'"
                ></div>
              </div>
            </div>
          </div>

          <!-- pfoot: DSP Pitch Engine Footer Stamp -->
          <div class="pt-2 border-t border-[#282824] flex items-center justify-between text-[10px] text-[#A1A1AA] shrink-0">
            <div class="flex items-center gap-1.5">
              <span class="material-symbols-rounded text-[#D5FF40] text-[13px]">bolt</span>
              <span>DSP Pitch Engine (Standar Konservatori)</span>
            </div>
          </div>
        </div>

      </section>

      <!-- ledger_divider: 1376x1 Hairline (#282824) -->
      <div class="w-full h-[1px] bg-[#282824] shrink-0"></div>

      <!-- ======================================================== -->
      <!-- 4. Session_Ledger_Card: FigCraft Exact (1376x395)         -->
      <!-- ======================================================== -->
      <section class="w-full flex-1 min-h-[220px] flex flex-col min-h-0 overflow-hidden">
        
        <!-- Top: Riwayat Arsip Rekaman Sesi Vokal & Kosongkan Riwayat Action -->
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-2 shrink-0">
          <div class="flex flex-col min-w-0">
            <!-- Exact FigCraft: No badge pill! -->
            <h2 class="text-[13.5px] font-semibold text-white">Riwayat Arsip Rekaman Sesi Vokal</h2>
            <p class="text-[10px] text-[#A1A1AA]">Telemetri 5 pilar dan rekaman audio tersimpan persisten di database cloud</p>
          </div>

          <!-- bclr: Kosongkan Riwayat (FigCraft: 155x32, fill #131313, stroke #282824) -->
          <button
            v-if="sessionsLedger.length > 0"
            type="button"
            @click="showClearModal = true"
            class="h-[30px] px-3.5 rounded-[5px] bg-[#131313] hover:bg-[#240A0A] border border-[#282824] hover:border-[#EF4444] text-[#C4C7BA] hover:text-[#EF4444] text-[10.5px] font-medium flex items-center gap-2 whitespace-nowrap shrink-0 self-start sm:self-auto cursor-pointer transition-colors"
          >
            <span class="material-symbols-rounded text-[13px]">delete</span>
            <span>Kosongkan Riwayat</span>
          </button>
        </div>

        <!-- Table Scroll Arena: enables full 1090px horizontal scroll on mobile & tablets -->
        <div v-if="sessionsLedger.length > 0" class="w-full flex-1 min-h-0 overflow-x-auto pb-2">
          <div class="min-w-[1090px] flex flex-col h-full">
            <!-- TH: Table Header Card Pill (1376x30, fill #191917, stroke #282824) -->
            <div class="w-full h-[30px] bg-[#191917] border border-[#282824] rounded-[4px] px-3 flex items-center text-[10.5px] text-[#A1A1AA] font-medium shrink-0 mb-1">
              <div class="w-[170px] shrink-0">Tanggal dan Waktu</div>
              <div class="flex-1 min-w-[200px]">Modul latihan</div>
              <div class="w-[110px] shrink-0">Durasi</div>
              <div class="w-[140px] shrink-0">Akurasi nada</div>
              <div class="w-[140px] shrink-0">Kontrol napas</div>
              <div class="w-[110px] shrink-0">Skor sesi</div>
              <div class="w-[220px] shrink-0 text-right pr-2">Aksi evaluasi</div>
            </div>

            <!-- Rows Container -->
            <div class="flex-1 min-h-0 overflow-y-auto space-y-1 pr-0.5">
              <div
                v-for="(s, idx) in sessionsLedger"
                :key="s.id"
                class="w-full h-[48px] px-3 flex items-center transition-colors group"
                :class="idx === 0 
                  ? 'bg-[#191917] border border-[#282824] rounded-[6px] shadow-sm' 
                  : 'border-b border-[#282824]/40 hover:bg-[#141413]'"
              >
                <!-- c1: Tanggal & waktu (170px) -->
                <div class="w-[170px] shrink-0 text-[10.5px] text-[#C0C2B8] whitespace-nowrap">
                  {{ s.date }}
                </div>

                <!-- c2: Modul latihan (flex-1) -->
                <div class="flex-1 min-w-[200px] flex items-center gap-2">
                  <span class="px-2 py-0.5 rounded-[4px] bg-[#131313] border border-[#282824] text-[#D5FF40] text-[9.5px] font-semibold shrink-0 tabular-nums">
                    {{ s.moduleBadge }}
                  </span>
                  <span class="text-[11.5px] font-medium text-white group-hover:text-[#D5FF40] transition-colors truncate">
                    {{ s.moduleTitle }}
                  </span>
                </div>

                <!-- c3: Durasi (110px) -->
                <div class="w-[110px] shrink-0 text-[10.5px] text-[#C0C2B8] font-mono">
                  {{ s.duration }}
                </div>

                <!-- c4: Akurasi nada (140px) -->
                <div class="w-[140px] shrink-0 text-[10.5px] font-semibold text-[#D5FF40] font-mono">
                  {{ s.pitchAcc }}
                </div>

                <!-- c5: Kontrol napas (140px) -->
                <div class="w-[140px] shrink-0 text-[10.5px] text-[#C0C2B8] font-mono">
                  {{ s.breathCtrl }}
                </div>

                <!-- c6: Skor sesi (110px) -->
                <div class="w-[110px] shrink-0 text-[11.5px] font-bold font-mono">
                  <span :class="s.score >= 80 ? 'text-[#D5FF40]' : (s.score >= 50 ? 'text-[#F59E0B]' : 'text-[#EF4444]')">{{ s.score }}</span>
                </div>

                <!-- c7: Aksi evaluasi (220px) — Exact FigCraft: ONLY Bandingkan and Lihat Rapor! -->
                <div class="w-[220px] shrink-0 flex items-center justify-end gap-2 pr-1">
                  <button
                    type="button"
                    @click="openComparison(s)"
                    class="h-[28px] px-3 rounded-[4px] bg-[#131313] hover:bg-[#20201E] border border-[#282824] hover:border-[#3E520A] text-white text-[10px] font-medium cursor-pointer transition-colors"
                  >
                    Bandingkan
                  </button>
                  <button
                    type="button"
                    @click="handleViewReport(s.id)"
                    class="h-[28px] px-3 rounded-[4px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[10px] font-bold flex items-center justify-center cursor-pointer transition-[background-color,border-color,color,transform] active:scale-95 shadow-sm"
                  >
                    Lihat Rapor
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Screen_10_Empty_State (Empty_Report_Card 640x341, FigCraft Exact) -->
        <div v-else class="h-full flex items-center justify-center p-4">
            <div class="w-full max-w-[640px] bg-[#191917] border border-[#282824] rounded-[8px] p-6 sm:p-8 flex flex-col gap-4 shadow-2xl">
              <!-- Hdr_Row -->
              <div class="flex items-center gap-3.5">
                <div class="w-[42px] h-[42px] rounded-[6px] bg-[#131313] border border-[#282824] flex items-center justify-center text-[#D5FF40] shrink-0">
                  <span class="material-symbols-rounded text-[#D5FF40] text-[20px]">graphic_eq</span>
                </div>
                <div class="flex flex-col">
                  <h3 class="text-[16px] font-semibold text-white tracking-tight">Studio Rekam Siap Digunakan</h3>
                  <p class="text-[11px] text-[#A1A1AA]">Belum ada rekaman sesi vokal aktif untuk dievaluasi</p>
                </div>
              </div>

              <!-- div -->
              <div class="w-full h-[1px] bg-[#282824]"></div>

              <!-- desc -->
              <p class="text-[11px] text-[#C0C2B8] leading-relaxed">
                Belum ada arsip sesi yang tersimpan. Rekam sesi vokal di Studio untuk membangun riwayat telemetri suara Anda.
              </p>

              <!-- F_List: 3 Bullet Features -->
              <div class="space-y-1.5 text-[11px] text-white">
                <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span><span class="font-semibold text-white">Deteksi Register:</span> <span class="text-[#C0C2B8]">Klasifikasi register suara secara otomatis</span></span></div>
                <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span><span class="font-semibold text-white">Pengukuran Intonasi:</span> <span class="text-[#C0C2B8]">Evaluasi akurasi nada dengan standar konservatori</span></span></div>
                <div class="flex items-start gap-2"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span><span class="font-semibold text-white">Arsip Permanen:</span> <span class="text-[#C0C2B8]">Simpan dan bandingkan riwayat latihan vokal Anda</span></span></div>
              </div>

              <!-- Btn_Start_Studio -->
              <router-link
                to="/studio"
                class="h-[44px] px-5 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] text-[12px] font-bold inline-flex items-center justify-center gap-2 transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-95 self-start mt-2"
              >
                <span>Mulai Rekam di Studio</span>
                <span class="material-symbols-rounded text-[14px]">arrow_forward</span>
              </router-link>
            </div>
          </div>

      </section>
      </template>

    </div>

    <!-- ======================================================== -->
    <!-- Safety_Modal: FigCraft Screen_12_Hapus_Konfirmasi_Modal Exact (520x220) -->
    <!-- ======================================================== -->
    <div
      v-if="showClearModal"
      data-testid="safety-clear-overlay"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/82 backdrop-blur-[2px]"
      @click.self="showClearModal = false"
    >
      <div
        data-testid="safety-clear-modal"
        class="w-[520px] max-w-[calc(100vw-32px)] h-[220px] rounded-[16px] bg-[#191917] border border-[#282824] px-[24px] py-[20px] shadow-[0_16px_40px_rgba(0,0,0,0.55)] flex flex-col justify-between"
      >
        <!-- Top (32px) -->
        <div class="h-[32px] flex items-center justify-between shrink-0">
          <div class="flex items-center gap-[8px]">
            <span class="material-symbols-rounded text-[#EF4444] text-[20px] shrink-0">warning</span>
            <h3 class="text-[15px] font-bold text-white leading-[23px]">
              Konfirmasi Pengosongan Riwayat
            </h3>
          </div>
          <button
            type="button"
            data-testid="safety-close-x"
            @click="showClearModal = false"
            class="w-[32px] h-[32px] rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#3E520A] text-[#A1A1AA] hover:text-white flex items-center justify-center cursor-pointer transition-colors shrink-0"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>

        <!-- Mid -->
        <div class="flex flex-col gap-[4px]">
          <p class="font-semibold text-white text-[12px] leading-[18px]">
            Apakah Anda yakin ingin menghapus seluruh rekaman?
          </p>
          <p class="text-[#A1A1AA] text-[11px] leading-[17px]">
            Tindakan ini permanen. Semua riwayat sesi telemetri vokal dan rekaman audio lokal akan dihapus dari peramban dan cloud.
          </p>
        </div>

        <!-- Bot (38px) -->
        <div class="h-[38px] flex items-center justify-end gap-[10px] shrink-0">
          <button
            type="button"
            data-testid="safety-cancel-btn"
            :disabled="isDeleting"
            @click="showClearModal = false"
            class="h-[38px] px-[14px] rounded-[8px] bg-[#131313] hover:bg-[#20201E] border border-[#282824] text-[11.5px] font-semibold text-white cursor-pointer transition-colors"
          >
            Batal
          </button>
          <button
            type="button"
            data-testid="confirm-clear-history-btn"
            :disabled="isDeleting"
            @click="confirmClearHistory"
            class="h-[38px] px-[14px] rounded-[8px] bg-[#EF4444] hover:bg-[#dc2626] disabled:opacity-50 text-white text-[11.5px] font-semibold flex items-center gap-[8px] cursor-pointer transition-colors shadow-sm"
          >
            <span class="material-symbols-rounded text-[14px]">delete</span>
            <span>{{ isDeleting ? 'Menghapus...' : 'Ya, Kosongkan Semua Riwayat' }}</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Comparison Modal -->
    <div
      v-if="showCompareModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm"
      @click.self="showCompareModal = false"
    >
      <div class="w-full max-w-[580px] rounded-[10px] bg-[#141413] border border-[#282824] p-5 shadow-2xl flex flex-col gap-4">
        <div class="flex items-center justify-between border-b border-[#282824] pb-3">
          <h3 class="text-sm font-bold text-white">Perbandingan Telemetri Antar Sesi</h3>
          <button
            type="button"
            @click="showCompareModal = false"
            class="w-6 h-6 rounded-[4px] bg-[#191917] border border-[#282824] text-[#A1A1AA] hover:text-white flex items-center justify-center cursor-pointer text-xs"
          >
            <span class="material-symbols-rounded text-[15px]">close</span>
          </button>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div class="rounded-[8px] bg-[#191917] border border-[#282824] p-4 flex flex-col gap-2">
            <span class="text-[10px] text-[#D5FF40] font-bold">Rekaman A</span>
            <div class="font-bold text-white text-sm">{{ compareSessionA?.moduleTitle }}</div>
            <div class="text-[11px] text-[#8E8E93]">{{ compareSessionA?.date }}</div>
            <div class="mt-2 pt-2 border-t border-[#282824] flex justify-between text-xs">
              <span class="text-[#A1A1AA]">Skor Intonasi:</span>
              <strong class="text-[#D5FF40] font-mono">{{ compareSessionA?.score }}</strong>
            </div>
            <div class="flex justify-between text-xs">
              <span class="text-[#A1A1AA]">Akurasi Nada:</span>
              <strong class="text-white font-mono">{{ compareSessionA?.pitchAcc }}</strong>
            </div>
          </div>

          <div class="rounded-[8px] bg-[#191917] border border-[#282824] p-4 flex flex-col gap-2">
            <span class="text-[10px] text-[#8E8E93] font-bold">Rekaman B</span>
            <div class="font-bold text-white text-sm">{{ compareSessionB?.moduleTitle }}</div>
            <div class="text-[11px] text-[#8E8E93]">{{ compareSessionB?.date }}</div>
            <div class="mt-2 pt-2 border-t border-[#282824] flex justify-between text-xs">
              <span class="text-[#A1A1AA]">Skor Intonasi:</span>
              <strong class="text-[#D5FF40] font-mono">{{ compareSessionB?.score }}</strong>
            </div>
            <div class="flex justify-between text-xs">
              <span class="text-[#A1A1AA]">Akurasi Nada:</span>
              <strong class="text-white font-mono">{{ compareSessionB?.pitchAcc }}</strong>
            </div>
          </div>
        </div>

        <div class="p-3 rounded-[6px] bg-[#1A2204] border border-[#3E520A] text-xs text-[#D5FF40]">
          Delta Akurasi: Selisih {{ Math.abs((compareSessionA?.score || 0) - (compareSessionB?.score || 0)) }} poin skor intonasi antar sesi rekaman.
        </div>

        <div class="flex justify-end gap-2 pt-2 border-t border-[#282824]">
          <button
            type="button"
            @click="showCompareModal = false"
            class="h-8 px-4 rounded-[4px] bg-[#191917] border border-[#282824] text-xs font-semibold text-white cursor-pointer"
          >
            Tutup
          </button>
          <button
            type="button"
            @click="showCompareModal = false; router.push({ path: '/comparison', query: { a: compareSessionA?.id, b: compareSessionB?.id } })"
            class="h-8 px-4 rounded-[4px] bg-[#D5FF40] text-black text-xs font-semibold cursor-pointer hover:brightness-110 transition"
          >
            Buka Komparasi Penuh
          </button>
        </div>
      </div>
    </div>

    <!-- ======================================================== -->
    <!-- SCREEN_06_RAPOR_DETAIL_MODAL (FigCraft Node 8590128148)  -->
    <!-- ======================================================== -->
    <SessionReportModal
      v-model="showReportModal"
      :report-id="activeReportSession?.id ?? null"
      :initial-report="activeReportSession"
      :all-reports="userReports"
      @compare="handleCompareFromModal"
      @reload-studio="handleReloadStudioFromModal"
    />

    <!-- ======================================================== -->
    <!-- SCREEN_07_KATALOG_LATIHAN_MODAL (FigCraft Node 8590128546) -->
    <!-- ======================================================== -->
    <ExerciseCatalogModal
      v-model="showCatalogModal"
      @select-drill="handleSelectDrillFromCatalog"
    />

    <!-- ======================================================== -->
    <!-- SCREEN_08_DETAIL_LATIHAN_MODAL (FigCraft Node 8590128999) -->
    <!-- ======================================================== -->
    <DrillDetailModal
      v-model="showDrillDetailModal"
      :drill="activeCatalogDrill"
      :system-config="catalogSystemConfig"
      :user-summary="catalogUserSummary"
      :show-back-to-catalog="true"
      @back-to-catalog="handleBackToCatalog"
      @start-drill="handleStartDrillFromModal"
    />

    <!-- ======================================================== -->
    <!-- SCREEN_09_MILESTONE_CELEBRATION (FigCraft Node 8590129384)-->
    <!-- ======================================================== -->
    <MilestoneCelebrationModal
      v-model="showMilestoneModal"
      :streak-data="streakStats"
      :fallback-streak-days="practiceStreakDays"
      :fallback-total-sessions="userReports.length"
      :fallback-total-seconds="totalRecordedSeconds"
      @claimed="val => { streakStats = val; }"
      @continue-practice="showCatalogModal = true"
    />

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Analitik Vokal dan Riwayat Progres"
      page-subtitle="Arsip Sesi, Karakter Suara, dan Kurva Intonasi"
      :has-local-catalog="true"
      @close="isNavOpen = false"
      @open-solfeggio="showCatalogModal = true"
    />

  </div>
</template>
