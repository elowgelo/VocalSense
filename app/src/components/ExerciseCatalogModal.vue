<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { api } from '../api/client';

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  initialCatalog: {
    type: Object,
    default: null,
  },
});

const emit = defineEmits(['update:modelValue', 'select-drill']);

const LEVEL_FILTERS = ['Semua Tingkat', 'Pemula', 'Menengah', 'Mahir'];

const isLoading = ref(false);
const loadError = ref('');
const activeFilter = ref('Semua Tingkat');
const hoveredId = ref(null);
const drills = ref([]);
const systemConfig = ref({
  pitch_tolerance_cents: 20,
  dsp_algorithm: 'YIN_v2.4',
  fft_window_size: 2048,
  free_tier_daily_drills: 5,
});
const userSummary = ref(null);

const filteredDrills = computed(() => {
  if (activeFilter.value === 'Semua Tingkat') return drills.value;
  return drills.value.filter((d) => d.level === activeFilter.value);
});

function applyCatalogPayload(payload) {
  if (!payload) return;
  if (Array.isArray(payload.drills)) {
    drills.value = payload.drills;
  }
  if (payload.system_config) {
    systemConfig.value = payload.system_config;
  }
  if (payload.user_summary) {
    userSummary.value = payload.user_summary;
  }
}

async function fetchCatalog() {
  if (props.initialCatalog?.drills?.length && drills.value.length === 0) {
    applyCatalogPayload(props.initialCatalog);
  }
  isLoading.value = drills.value.length === 0;
  loadError.value = '';
  try {
    const res = await api.getDrillsCatalog();
    applyCatalogPayload(res);
  } catch (err) {
    if (drills.value.length === 0) {
      loadError.value = err?.message || 'Gagal memuat katalog latihan dari server.';
    }
  } finally {
    isLoading.value = false;
  }
}

function closeModal() {
  hoveredId.value = null;
  emit('update:modelValue', false);
}

function handleSelectDrill(drill) {
  hoveredId.value = null;
  emit('select-drill', {
    drill,
    systemConfig: systemConfig.value,
    userSummary: userSummary.value,
  });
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
      hoveredId.value = null;
      fetchCatalog();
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
    data-testid="exercise-catalog-modal"
    class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/82 backdrop-blur-[2px]"
    @click.self="closeModal"
  >
    <!-- Screen_07_Katalog_Latihan_Modal: FigCraft Exercise_Catalog_Modal (1140x760) -->
    <div
      data-testid="exercise-catalog-card"
      class="w-[1140px] max-w-[calc(100vw-32px)] h-[760px] max-h-[calc(100vh-32px)] rounded-[16px] bg-[#191917] border border-[#282824] px-[28px] pt-[24px] pb-[20px] shadow-[0_16px_40px_rgba(0,0,0,0.55)] flex flex-col gap-[16px] font-['Poppins',sans-serif] overflow-hidden select-none"
    >
      <!-- Head (46px) -->
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 shrink-0 min-h-[46px]">
        <div class="flex flex-col gap-[2px]">
          <span class="text-[11px] font-semibold text-[#D5FF40] leading-[17px]">Katalog Latihan</span>
          <h2 class="text-[18px] font-bold text-white leading-[27px] tracking-tight">
            Pilih Modul Latihan Solfeggio dan Vokal
          </h2>
        </div>

        <!-- rbox: Filter Pills + Close Button -->
        <div class="flex items-center gap-[16px] shrink-0">
          <div class="flex items-center gap-[8px] flex-wrap">
            <button
              v-for="lvl in LEVEL_FILTERS"
              :key="lvl"
              type="button"
              :data-testid="`catalog-filter-${lvl}`"
              @click="activeFilter = lvl"
              class="h-[32px] px-[14px] rounded-[8px] text-[11px] font-semibold transition-colors cursor-pointer whitespace-nowrap"
              :class="activeFilter === lvl
                ? 'bg-[#D5FF40] text-[#0F0F0F]'
                : 'bg-[#131313] border border-[#282824] text-[#C0C2B8] hover:text-white hover:border-[#3E520A]'"
            >
              {{ lvl }}
            </button>
          </div>

          <button
            type="button"
            data-testid="catalog-close-x"
            @click="closeModal"
            class="w-[32px] h-[32px] rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#3E520A] text-[#C0C2B8] hover:text-white flex items-center justify-center cursor-pointer transition-colors shrink-0"
            title="Tutup Katalog"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>
      </div>

      <!-- Error Banner -->
      <div
        v-if="loadError"
        class="p-3 rounded-[10px] bg-[#221212] border border-[#EF4444]/40 flex items-center justify-between text-xs text-red-200 shrink-0"
      >
        <span>{{ loadError }}</span>
        <button
          type="button"
          @click="fetchCatalog"
          class="px-3 py-1 rounded-[6px] bg-[#EF4444] text-white text-[11px] font-semibold cursor-pointer"
        >
          Muat Ulang
        </button>
      </div>

      <!-- Loading Skeletons -->
      <div
        v-if="isLoading"
        class="flex-1 min-h-0 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 lg:grid-rows-2 gap-[12px]"
      >
        <div
          v-for="idx in 6"
          :key="idx"
          class="rounded-[16px] bg-[#131313] border border-[#282824] p-[14px] animate-pulse flex flex-col justify-between"
        >
          <div class="space-y-2.5">
            <div class="h-3 w-28 bg-[#282824] rounded"></div>
            <div class="h-5 w-48 bg-[#282824] rounded"></div>
            <div class="h-3.5 w-40 bg-[#282824] rounded"></div>
            <div class="h-8 w-full bg-[#282824]/70 rounded"></div>
          </div>
          <div class="h-8 w-full bg-[#282824]/50 rounded"></div>
        </div>
      </div>

      <!-- Cards_Grid (592px, 3x2 grid) -->
      <div
        v-else
        data-testid="catalog-cards-grid"
        class="flex-1 min-h-0 w-full grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-[12px] overflow-y-auto pr-0.5"
        :class="filteredDrills.length > 3 ? 'lg:grid-rows-2' : 'lg:grid-rows-1'"
      >
        <div
          v-for="drill in filteredDrills"
          :key="drill.id"
          :data-testid="`catalog-card-${drill.id}`"
          @mouseenter="hoveredId = drill.id"
          @mouseleave="hoveredId = null"
          @click="handleSelectDrill(drill)"
          class="h-full min-h-[240px] rounded-[16px] p-[14px] flex flex-col gap-[8px] transition-[width,left,transform,background-color,border-color] duration-150 cursor-pointer"
          :class="hoveredId === drill.id
            ? 'bg-[#191917] border-[1.5px] border-[#D5FF40]'
            : 'bg-[#131313] border border-[#282824]'"
        >
          <!-- Top_Meta -->
          <div class="h-[16px] flex items-center justify-between text-[10.5px] shrink-0">
            <span
              class="font-semibold transition-colors"
              :class="hoveredId === drill.id ? 'text-[#D5FF40]' : 'text-[#A1A1AA]'"
            >
              Tingkat: {{ drill.level }}
            </span>
            <span class="text-[#A1A1AA]">
              {{ drill.duration }}, {{ drill.phases }} fase<template v-if="drill.attempts_count > 0"> ({{ drill.attempts_count }}x)</template>
            </span>
          </div>

          <!-- Title -->
          <h3 class="text-[14px] font-semibold text-white leading-[21px]">
            {{ drill.title }}
          </h3>

          <!-- Formula -->
          <div class="text-[11px] font-medium text-white leading-[17px]">
            {{ drill.formula }}
          </div>

          <!-- Desc -->
          <p class="text-[10px] text-[#C0C2B8] leading-[15px] line-clamp-3">
            {{ drill.short_desc || drill.desc }}
          </p>

          <!-- Clean FigCraft Spacer (Zero Inner Box) -->
          <div class="flex-1"></div>

          <!-- B_Row (32px) -->
          <div class="h-[32px] flex items-center justify-between gap-2 shrink-0">
            <span class="text-[10px] text-[#A1A1AA] truncate">{{ drill.spec }}</span>
            <button
              type="button"
              :data-testid="`catalog-open-${drill.id}`"
              @click.stop="handleSelectDrill(drill)"
              class="h-[32px] px-[12px] rounded-[8px] text-[11px] flex items-center gap-1 shrink-0 cursor-pointer transition-colors"
              :class="hoveredId === drill.id
                ? 'bg-[#D5FF40] border border-[#D5FF40] text-[#0F0F0F] font-bold'
                : 'bg-[#131313] border border-[#282824] text-white font-semibold'"
            >
              <span>{{ hoveredId === drill.id ? 'Buka Latihan' : 'Pilih Modul' }}</span>
              <span class="material-symbols-rounded text-[14px]">arrow_forward</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Foot (44px) -->
      <div class="h-[44px] pt-[8px] flex items-center justify-between gap-4 shrink-0">
        <span class="text-[10px] text-[#A1A1AA] truncate">
          Tekan Buka Latihan untuk melihat instruksi 3 fase pelatihan solfeggio
        </span>
        <button
          type="button"
          data-testid="catalog-close-btn"
          @click="closeModal"
          class="h-[36px] px-[14px] rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#3E520A] text-[11.5px] font-semibold text-white cursor-pointer transition-colors shrink-0"
        >
          Tutup Katalog
        </button>
      </div>
    </div>
  </div>
</template>
