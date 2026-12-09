<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { api } from '../api/client';

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  streakData: {
    type: Object,
    default: null,
  },
  fallbackStreakDays: {
    type: Number,
    default: 0,
  },
  fallbackTotalSessions: {
    type: Number,
    default: 0,
  },
  fallbackTotalSeconds: {
    type: Number,
    default: 0,
  },
});

const emit = defineEmits(['update:modelValue', 'claimed', 'continue-practice']);

const liveStats = ref(null);
const isClaiming = ref(false);
const hoveredPill = ref(null);

const activeStats = computed(() => liveStats.value || props.streakData || {});

const displayStreakDays = computed(() => {
  const s = activeStats.value?.current_streak_days;
  if (typeof s === 'number') return s;
  return props.fallbackStreakDays || 0;
});

const displayTotalSessions = computed(() => {
  const s = activeStats.value?.total_sessions ?? activeStats.value?.total_drills_completed;
  if (typeof s === 'number') return s;
  return props.fallbackTotalSessions || 0;
});

const displayMinutesText = computed(() => {
  const mins = activeStats.value?.total_minutes;
  if (typeof mins === 'number') return `${mins} Menit`;
  const sec = props.fallbackTotalSeconds || 0;
  const calc = sec > 0 ? Math.max(1, Math.round(sec / 60)) : 0;
  return `${calc} Menit`;
});

const displayRewardXp = computed(() => {
  const xp = activeStats.value?.daily_reward_xp;
  return typeof xp === 'number' ? xp : 150;
});

const displayTotalXp = computed(() => {
  const xp = activeStats.value?.total_xp;
  return typeof xp === 'number' ? xp : displayRewardXp.value;
});

const isClaimedToday = computed(() => !!activeStats.value?.claimed_today);

const unlockedBadgesCount = computed(() => {
  if (typeof activeStats.value?.unlocked_badges_count === 'number') {
    return activeStats.value.unlocked_badges_count;
  }
  const list = activeStats.value?.badges;
  if (Array.isArray(list)) {
    return list.filter((b) => b.unlocked).length;
  }
  return displayTotalSessions.value > 0 ? 1 : 0;
});

const unlockedBadgesLabel = computed(() => {
  if (activeStats.value?.unlocked_badges_summary) {
    return activeStats.value.unlocked_badges_summary;
  }
  const list = activeStats.value?.badges;
  if (Array.isArray(list)) {
    const names = list.filter((b) => b.unlocked).map((b) => b.name);
    if (names.length > 0) return names.slice(0, 2).join(' dan ');
  }
  return 'Belum ada lencana terbuka';
});

const nextTargetDays = computed(() => activeStats.value?.next_target_days || 14);
const nextTargetBadge = computed(() => activeStats.value?.next_target_badge || 'Vokal Virtuoso');

async function refreshStreak() {
  try {
    const res = await api.getStreak();
    if (res) liveStats.value = res;
  } catch {}
}

function closeModal() {
  hoveredPill.value = null;
  emit('update:modelValue', false);
}

async function handleClaimAndContinue() {
  if (isClaiming.value) return;
  if (isClaimedToday.value) {
    closeModal();
    emit('continue-practice');
    return;
  }
  isClaiming.value = true;
  try {
    const res = await api.claimDailyStreakReward();
    if (res) {
      liveStats.value = res;
      emit('claimed', res);
    }
  } catch {} finally {
    isClaiming.value = false;
    closeModal();
    emit('continue-practice');
  }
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
      hoveredPill.value = null;
      refreshStreak();
    }
  },
  { immediate: true }
);

onMounted(() => {
  window.addEventListener('keydown', handleKeydown);
});

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown);
});
</script>

<template>
  <div
    v-if="modelValue"
    data-testid="milestone-celebration-modal"
    class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/92 backdrop-blur-[2px]"
    @click.self="closeModal"
  >
    <!-- Screen_09_Milestone_Celebration: FigCraft Frameless_Streak_Stage (780x560) -->
    <div
      data-testid="milestone-stage"
      class="w-[780px] max-w-[calc(100vw-32px)] min-h-[480px] sm:h-[560px] flex flex-col items-center justify-center gap-[18px] font-['Poppins',sans-serif] select-none text-center"
    >
      <!-- Aura_Outer (96x96) -> Aura_Inner (64x64) -> ico_flame (28x28) -->
      <div class="w-[96px] h-[96px] rounded-full bg-[#1F2818] border-[1.5px] border-[#2E3D1E] flex items-center justify-center shrink-0">
        <div class="w-[64px] h-[64px] rounded-full bg-[#191917] flex items-center justify-center">
          <span class="material-symbols-rounded text-[#D5FF40] text-[32px]">local_fire_department</span>
        </div>
      </div>

      <!-- Title_Box -->
      <div class="w-full flex flex-col items-center gap-[6px]">
        <span class="text-[12px] font-semibold text-[#D5FF40] leading-[18px]">
          Pencapaian Konsistensi Vokal Harian
        </span>
        <h2 class="text-[28px] sm:text-[34px] font-bold text-white leading-tight tracking-tight">
          {{ displayStreakDays > 0 ? `Streak ${displayStreakDays} Hari Berturut-turut!` : 'Aktifkan Streak Latihan Harian!' }}
        </h2>
        <p class="text-[12.5px] text-[#C0C2B8] max-w-[640px] leading-[19px]">
          Konsistensi vokal Anda luar biasa. Rutinitas latihan harian Anda berhasil mengunci stabilitas laring pada standar konservatori.
        </p>
      </div>

      <!-- Rewards_Strip (3 pills, hover-only #D5FF40 border, zero nested boxes) -->
      <div class="flex flex-wrap sm:flex-nowrap items-center justify-center gap-[14px]">
        <!-- Pill 1: XP -->
        <div
          data-testid="milestone-pill-xp"
          @mouseenter="hoveredPill = 'xp'"
          @mouseleave="hoveredPill = null"
          class="w-[210px] h-[72px] rounded-[16px] bg-[#191917] px-[14px] flex items-center gap-[10px] text-left shadow-[0_4px_16px_rgba(0,0,0,0.22)] transition-colors"
          :class="hoveredPill === 'xp' ? 'border-[1.2px] border-[#D5FF40]' : 'border border-[#282824]'"
        >
          <div class="w-[32px] h-[32px] rounded-full bg-[#1F2818] flex items-center justify-center shrink-0">
            <span class="material-symbols-rounded text-[#D5FF40] text-[18px]">bolt</span>
          </div>
          <div class="flex flex-col gap-[1px] min-w-0">
            <span class="text-[14px] font-bold text-[#D5FF40] leading-[20px]">+{{ displayRewardXp }} XP</span>
            <span class="text-[10.5px] text-[#A1A1AA] leading-[15px] truncate">
              {{ isClaimedToday ? `Total ${displayTotalXp} XP Aktif` : 'Poin Kebiasaan Harian' }}
            </span>
          </div>
        </div>

        <!-- Pill 2: Lencana -->
        <div
          data-testid="milestone-pill-badges"
          @mouseenter="hoveredPill = 'badges'"
          @mouseleave="hoveredPill = null"
          class="w-[240px] h-[72px] rounded-[16px] bg-[#191917] px-[14px] flex items-center gap-[10px] text-left shadow-[0_4px_16px_rgba(0,0,0,0.22)] transition-colors"
          :class="hoveredPill === 'badges' ? 'border-[1.2px] border-[#D5FF40]' : 'border border-[#282824]'"
        >
          <div class="w-[32px] h-[32px] rounded-full bg-[#131313] flex items-center justify-center shrink-0">
            <span class="material-symbols-rounded text-[#D5FF40] text-[18px]">workspace_premium</span>
          </div>
          <div class="flex flex-col gap-[1px] min-w-0">
            <span class="text-[13.5px] font-semibold text-white leading-[20px]">
              {{ unlockedBadgesCount }} Lencana Terbuka
            </span>
            <span class="text-[10.5px] text-[#A1A1AA] leading-[15px] truncate">
              {{ unlockedBadgesLabel }}
            </span>
          </div>
        </div>

        <!-- Pill 3: Sesi Rekaman -->
        <div
          data-testid="milestone-pill-sessions"
          @mouseenter="hoveredPill = 'sessions'"
          @mouseleave="hoveredPill = null"
          class="w-[210px] h-[72px] rounded-[16px] bg-[#191917] px-[14px] flex items-center gap-[10px] text-left shadow-[0_4px_16px_rgba(0,0,0,0.22)] transition-colors"
          :class="hoveredPill === 'sessions' ? 'border-[1.2px] border-[#D5FF40]' : 'border border-[#282824]'"
        >
          <div class="w-[32px] h-[32px] rounded-full bg-[#131313] flex items-center justify-center shrink-0">
            <span class="material-symbols-rounded text-[#D5FF40] text-[18px]">music_note</span>
          </div>
          <div class="flex flex-col gap-[1px] min-w-0">
            <span class="text-[13.5px] font-semibold text-white leading-[20px]">
              {{ displayTotalSessions }} Sesi Rekaman
            </span>
            <span class="text-[10.5px] text-[#A1A1AA] leading-[15px] truncate">
              {{ displayMinutesText }} Total Suara
            </span>
          </div>
        </div>
      </div>

      <!-- Btn_Claim_Daily_Reward -->
      <button
        type="button"
        data-testid="milestone-claim-btn"
        :disabled="isClaiming"
        @click="handleClaimAndContinue"
        class="h-[44px] px-[20px] rounded-[10px] bg-[#D5FF40] hover:bg-[#c6f030] disabled:opacity-60 text-[#191917] text-[13.5px] font-semibold inline-flex items-center justify-center gap-[8px] cursor-pointer transition-[background-color,border-color,color,transform] active:scale-[0.98] shadow-sm"
      >
        <span class="material-symbols-rounded text-[#191917] text-[16px]">auto_awesome</span>
        <span>
          {{ isClaiming
            ? 'Mengklaim Hadiah...'
            : (isClaimedToday ? 'Hadiah Terklaim • Lanjutkan Latihan' : 'Klaim Hadiah Harian dan Lanjutkan Latihan') }}
        </span>
      </button>

      <!-- sub_foot -->
      <div class="text-[11px] text-[#A1A1AA] leading-[17px]">
        Target berikutnya: Pertahankan {{ nextTargetDays }} hari berturut-turut untuk membuka lencana {{ nextTargetBadge }}
      </div>
    </div>
  </div>
</template>
