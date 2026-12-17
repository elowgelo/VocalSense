<template>
  <div class="profile-view min-h-screen bg-[#0F0F0F] text-white font-['Poppins'] px-4 sm:px-8 py-5 pb-10 flex flex-col gap-4 selection:bg-[#D5FF40] selection:text-[#0F0F0F]">
    <!-- Top_Nav (48px) -->
    <header class="h-12 shrink-0 rounded-[10px] bg-[#191917] border border-[#282824] px-4 flex items-center justify-between gap-4">
      <div class="flex items-center gap-3 min-w-0">
        <button
          type="button"
          data-testid="profile-burger-btn"
          @click="isNavOpen = true"
          class="w-8 h-8 rounded-[6px] bg-[#131313] border border-[#282824] hover:border-[#3E520A] hover:text-[#D5FF40] flex items-center justify-center text-white transition-colors cursor-pointer shrink-0"
          title="Menu Navigasi dan Pengaturan"
        >
          <span class="material-symbols-rounded text-[18px]">menu</span>
        </button>

        <router-link to="/" class="text-[13.5px] font-semibold text-white hover:text-[#D5FF40] transition-colors whitespace-nowrap shrink-0">
          VocalSense AI
        </router-link>
        <span class="hidden sm:inline text-[#52525B] text-xs shrink-0">/</span>
        <span class="hidden sm:inline text-xs text-[#A1A1AA] truncate">Profil Vokalis</span>
      </div>

      <div class="flex items-center gap-2 sm:gap-2.5 shrink-0">
        <router-link
          v-if="!isOwnProfile"
          to="/"
          class="h-[34px] px-3 sm:px-3.5 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[11.5px] font-medium text-white flex items-center whitespace-nowrap transition-colors"
        >
          Beranda
        </router-link>
        <router-link
          to="/studio"
          class="h-[34px] px-3 sm:px-4 rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#191917] text-[11.5px] font-semibold flex items-center whitespace-nowrap transition-colors"
        >
          <span class="sm:hidden">Studio</span>
          <span class="hidden sm:inline">{{ isOwnProfile ? 'Kembali ke Studio' : 'Buka Studio Vokal' }}</span>
        </router-link>
      </div>
    </header>

    <!-- Loading Skeleton -->
    <div v-if="isLoading" class="flex-1 flex items-center justify-center">
      <div class="flex flex-col items-center gap-3 text-[#C0C2B8]">
        <div class="w-8 h-8 rounded-full border-2 border-[#D5FF40] border-t-transparent animate-spin"></div>
        <span class="text-xs">Memuat profil bio-akustik...</span>
      </div>
    </div>

    <!-- Private / Not Found Guard -->
    <div v-else-if="accessError" class="flex-1 flex items-center justify-center">
      <div class="max-w-md w-full rounded-[16px] bg-[#191917] border border-[#282824] p-7 text-center flex flex-col items-center gap-3 shadow-2xl">
        <div class="w-12 h-12 rounded-full bg-[#131313] border border-[#282824] flex items-center justify-center text-[#D5FF40]">
          <span class="material-symbols-rounded text-[22px]">lock</span>
        </div>
        <h1 class="text-base font-semibold text-white">{{ accessErrorTitle }}</h1>
        <p class="text-xs text-[#A1A1AA] leading-relaxed">{{ accessError }}</p>
        <router-link
          to="/"
          class="mt-2 h-9 px-4 rounded-[8px] bg-[#D5FF40] text-[#191917] text-xs font-semibold flex items-center"
        >
          Kembali ke Beranda
        </router-link>
      </div>
    </div>

    <!-- Main Profile Body -->
    <template v-else>
      <!-- Hero_Profile_Card -->
      <section class="shrink-0 rounded-[16px] bg-[#191917] border border-[#282824] px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
        <div class="flex items-center gap-5 min-w-0">
          <!-- Avatar_Box (60x60) -->
          <div class="w-[60px] h-[60px] rounded-full bg-[#131313] border-2 border-[#D5FF40] shrink-0 overflow-hidden flex items-center justify-center">
            <img
              v-if="profile.avatar_url"
              :src="profile.avatar_url"
              :alt="user.name"
              class="w-full h-full object-cover"
            />
            <span v-else class="text-lg font-bold text-white tracking-tight">{{ initials }}</span>
          </div>

          <div class="flex flex-col gap-1 min-w-0">
            <div class="flex flex-wrap items-center gap-2.5">
              <h1 class="text-[18px] font-bold text-white leading-tight truncate">{{ user.name }}</h1>
              <span class="text-xs text-[#A1A1AA] font-medium">@{{ profile.username }}</span>
              <span class="inline-flex items-center px-2 py-0.5 rounded-[5px] bg-[#1F2605] text-[#D5FF40] text-[10px] font-semibold">
                {{ stats.level_badge }}
              </span>
            </div>

            <p class="text-[11.5px] text-[#A1A1AA] truncate">{{ heroSubtitle }}</p>

            <div class="flex flex-wrap items-center gap-x-4 gap-y-1 pt-1 text-[11.5px]">
              <span>
                <strong class="text-white font-semibold tabular-nums">{{ stats.total_sessions }}</strong>
                <span class="text-[#8E8E93] ml-1">Sesi Rekaman</span>
              </span>
              <span class="hidden sm:inline-block w-[1px] h-3 bg-[#2A2A26]"></span>
              <span>
                <strong class="text-white font-semibold tabular-nums">{{ stats.avg_stability }}%</strong>
                <span class="text-[#8E8E93] ml-1">Stabilitas Nada</span>
              </span>
              <span class="hidden sm:inline-block w-[1px] h-3 bg-[#2A2A26]"></span>
              <span>
                <strong class="text-white font-semibold tabular-nums">{{ stats.current_streak_days }} Hari</strong>
                <span class="text-[#8E8E93] ml-1">Streak Latihan</span>
              </span>
              <span class="hidden sm:inline-block w-[1px] h-3 bg-[#2A2A26]"></span>
              <span>
                <strong class="text-white font-semibold tabular-nums">Level {{ stats.vocal_level }}</strong>
                <span class="text-[#8E8E93] ml-1">Tingkat Vokal</span>
              </span>
            </div>
          </div>
        </div>

        <div class="flex items-center gap-2.5 shrink-0">
          <button
            type="button"
            @click="shareProfileLink"
            class="h-9 px-4 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-xs font-medium text-white transition-colors cursor-pointer"
          >
            {{ shareCopied ? 'Tautan Tersalin' : 'Bagikan Profil' }}
          </button>

          <router-link
            v-if="isOwnProfile"
            to="/settings#profil"
            class="h-9 px-4 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-xs font-medium text-white flex items-center transition-colors"
          >
            Edit Profil
          </router-link>
        </div>
      </section>

      <!-- Main_Grid -->
      <main class="flex flex-col gap-4">
        <!-- Top Row: Rekaman Audio & Tentang -->
        <div class="grid grid-cols-1 lg:grid-cols-[1.72fr_1fr] gap-4 items-stretch">
          <!-- Vocal_Archives_Card -->
          <section class="rounded-[16px] bg-[#191917] border border-[#282824] px-5 py-4 flex flex-col shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
            <div class="pb-3 border-b border-[#262622] flex items-center justify-between gap-2 shrink-0">
              <h2 class="text-[13.5px] font-semibold text-white">Rekaman Audio Terpilih</h2>
              <span class="text-[11.5px] text-[#8E8E93]">{{ stats.total_sessions }} Sesi Tersimpan</span>
            </div>

            <!-- Recordings List (anchored cleanly to top) -->
            <div v-if="featuredRecordings.length > 0" class="pt-3 flex flex-col gap-2">
              <div
                v-for="(rec, idx) in featuredRecordings"
                :key="rec.id"
                class="rounded-[10px] bg-[#131313] border border-[#262622] hover:border-[#D5FF40]/60 px-3.5 py-2.5 grid grid-cols-[22px_34px_minmax(0,1fr)_auto] items-center gap-3.5 transition-colors"
              >
                <span class="text-[11px] text-[#A1A1AA] font-mono text-center">{{ String(idx + 1).padStart(2, '0') }}</span>

                <button
                  type="button"
                  @click="togglePlayRecording(rec)"
                  :aria-label="playingId === rec.id ? 'Hentikan audio' : 'Putar audio'"
                  class="w-[34px] h-[34px] rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#191917] flex items-center justify-center transition-transform active:scale-95 cursor-pointer"
                >
                  <span v-if="playingId === rec.id" class="material-symbols-rounded text-[18px]">pause</span>
                  <span v-else class="material-symbols-rounded text-[18px]">play_arrow</span>
                </button>

                <div class="min-w-0">
                  <div class="text-[12.5px] font-semibold text-white truncate">{{ rec.song_title }}</div>
                  <div class="text-[10.5px] text-[#8E8E93] truncate">{{ rec.subtitle }}</div>
                </div>

                <div class="flex items-center gap-4 shrink-0">
                  <span class="hidden sm:inline-block w-[148px] text-right text-[11px] text-[#A1A1AA]">
                    Puncak {{ rec.peak_note }} (<span class="font-mono tabular-nums">{{ rec.peak_freq_hz }}</span> Hz)
                  </span>
                  <span class="px-2.5 py-1 rounded-[6px] bg-[#1F2605] text-[#D5FF40] text-[11px] font-semibold tabular-nums">
                    {{ rec.pitch_accuracy }}% Akurasi
                  </span>
                  <span class="text-[11px] text-[#8E8E93] font-mono w-[44px] text-right tabular-nums">
                    {{ formatDuration(rec.duration_seconds) }}
                  </span>
                </div>
              </div>
            </div>

            <!-- Empty Recordings State -->
            <div v-else class="flex-1 flex flex-col items-center justify-center text-center py-6 gap-3">
              <p class="text-xs text-[#A1A1AA]">Belum ada rekaman audio vokal yang tersimpan.</p>
              <router-link
                to="/studio"
                class="h-8 px-4 rounded-[8px] bg-[#D5FF40] text-[#191917] text-[11.5px] font-semibold flex items-center"
              >
                Mulai Rekaman Pertama di Studio
              </router-link>
            </div>

            <div class="pt-3 mt-auto border-t border-[#262622] flex items-center justify-between gap-2 shrink-0">
              <span class="text-[11px] text-[#A1A1AA]">
                Format arsip WebM/Opus dan WAV {{ Math.round((profile.preferred_sample_rate || 48000) / 1000) }} kHz
              </span>
              <router-link
                v-if="isOwnProfile"
                to="/analytics"
                class="h-8 px-3.5 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white flex items-center transition-colors"
              >
                Lihat Semua Riwayat
              </router-link>
            </div>
          </section>

          <!-- Bio_Card -->
          <section class="rounded-[16px] bg-[#191917] border border-[#282824] px-5 py-4 flex flex-col shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
            <div class="pb-3 border-b border-[#262622] flex items-center justify-between gap-2 shrink-0">
              <h2 class="text-[13.5px] font-semibold text-white">Tentang</h2>
              <span class="px-2 py-0.5 rounded-[5px] bg-[#131313] border border-[#282824] text-[10px] font-medium text-[#C0C2B8]">
                {{ stats.level_badge }}
              </span>
            </div>

            <p class="py-3 border-b border-[#262622] text-[12px] leading-[18px] text-[#C4C7BA] line-clamp-3 shrink-0">
              {{ resolvedBio }}
            </p>

            <div class="divide-y divide-[#232320] text-[12px]">
              <div class="flex items-center justify-between gap-2 py-2.5">
                <span class="text-[#8E8E93]">Klasifikasi Fach</span>
                <span class="font-semibold text-white text-right">{{ profile.voice_type || 'Belum Dikalibrasi' }}</span>
              </div>
              <div class="flex items-center justify-between gap-2 py-2.5">
                <span class="text-[#8E8E93]">Rentang Nada</span>
                <span class="font-semibold text-white text-right">
                  {{ profile.lowest_note && profile.highest_note ? `${profile.lowest_note} - ${profile.highest_note}` : 'Belum Diuji' }}{{ profile.vocal_range_octaves ? ` (${profile.vocal_range_octaves} Oktaf)` : '' }}
                </span>
              </div>
              <div class="flex items-center justify-between gap-2 py-2.5">
                <span class="text-[#8E8E93]">Standar Tuning</span>
                <span class="font-semibold text-white text-right">A4 = {{ profile.tuning_standard_hz || 440 }} Hz</span>
              </div>
              <div class="flex items-center justify-between gap-2 py-2.5">
                <span class="text-[#8E8E93]">Perangkat Audio</span>
                <span class="font-semibold text-white text-right truncate max-w-[240px]">{{ detectedAudioDevice }}</span>
              </div>
              <div class="flex items-center justify-between gap-2 py-2.5">
                <span class="text-[#8E8E93]">Keseimbangan Resonansi</span>
                <span class="font-semibold text-white text-right">
                  <span class="font-mono tabular-nums">{{ stats.resonance_balance.chest_pct }}%</span> Chest / <span class="font-mono tabular-nums">{{ stats.resonance_balance.head_pct }}%</span> Head
                </span>
              </div>
            </div>
          </section>
        </div>

        <!-- Bottom Row: Heatmap & Pencapaian Vokal (natural proportions, no stretch) -->
        <div class="grid grid-cols-1 lg:grid-cols-[1.72fr_1fr] gap-4 items-start">
          <!-- Heatmap_Card -->
          <section class="h-auto rounded-[16px] bg-[#191917] border border-[#282824] px-5 py-4 flex flex-col shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
            <div class="pb-3 border-b border-[#262622] flex items-center justify-between gap-2 shrink-0">
              <h2 class="text-[13.5px] font-semibold text-white">Aktivitas Latihan Vokal</h2>
              <span class="text-[11.5px] text-[#8E8E93]">{{ heatmap.total_year_sessions }} Sesi di {{ heatmap.year }}</span>
            </div>

            <!-- 4-Column Structured Stat Bar -->
            <div class="py-2.5 border-b border-[#262622] grid grid-cols-2 sm:grid-cols-4 gap-4 shrink-0">
              <div>
                <div class="text-[10.5px] text-[#8E8E93]">Total Sesi</div>
                <div class="text-[13.5px] font-semibold text-white tabular-nums">{{ stats.total_sessions }}</div>
              </div>
              <div class="sm:border-l border-[#262622] sm:pl-4">
                <div class="text-[10.5px] text-[#8E8E93]">Streak Aktif</div>
                <div class="text-[13.5px] font-semibold text-[#D5FF40] tabular-nums">{{ stats.current_streak_days }} Hari</div>
              </div>
              <div class="sm:border-l border-[#262622] sm:pl-4">
                <div class="text-[10.5px] text-[#8E8E93]">Rekor Terpanjang</div>
                <div class="text-[13.5px] font-semibold text-white tabular-nums">{{ stats.longest_streak_days }} Hari</div>
              </div>
              <div class="sm:border-l border-[#262622] sm:pl-4">
                <div class="text-[10.5px] text-[#8E8E93]">Konsistensi Akustik</div>
                <div class="text-[13.5px] font-semibold text-white tabular-nums">{{ stats.avg_accuracy }}%</div>
              </div>
            </div>

            <!-- 52x7 Heatmap Matrix -->
            <div v-if="heatmap.hidden_by_privacy" class="py-10 flex items-center justify-center text-xs text-[#A1A1AA]">
              Aktivitas latihan harian disembunyikan oleh pengaturan privasi vokalis.
            </div>
            <div v-else class="py-3 flex flex-col gap-2">
              <div class="pl-8 grid grid-cols-12 text-[10.5px] text-[#8E8E93]">
                <span v-for="m in monthLabels" :key="m">{{ m }}</span>
              </div>
              <div class="flex gap-2.5 items-stretch">
                <div class="w-6 shrink-0 flex flex-col justify-between py-0.5 text-[10px] leading-none text-[#A1A1AA]">
                  <span>Sen</span>
                  <span>Rab</span>
                  <span>Jum</span>
                  <span>Min</span>
                </div>
                <div class="flex-1 grid grid-cols-[repeat(52,minmax(0,1fr))] gap-[3.5px]">
                  <div
                    v-for="(week, wIdx) in heatmapWeeks"
                    :key="wIdx"
                    class="flex flex-col gap-[3.5px]"
                  >
                    <div
                      v-for="cell in week"
                      :key="cell.date"
                      data-heatmap-cell="1"
                      :title="`${cell.date}: ${cell.count} sesi`"
                      class="w-full aspect-square rounded-[3px] border border-white/[0.03] transition-colors"
                      :style="{ backgroundColor: cellColor(cell.count) }"
                    ></div>
                  </div>
                </div>
              </div>
            </div>

            <div class="pt-2.5 border-t border-[#262622] flex items-center justify-between gap-2 text-[11px] text-[#A1A1AA] shrink-0">
              <span>Sesi Terakhir: {{ heatmap.last_session_summary }}</span>
              <div class="flex items-center gap-1.5">
                <span>Sedikit</span>
                <span class="w-2.5 h-2.5 rounded-[2px] bg-[#1E1E1C] border border-[#2C2C28]"></span>
                <span class="w-2.5 h-2.5 rounded-[2px] bg-[#2A3309]"></span>
                <span class="w-2.5 h-2.5 rounded-[2px] bg-[#536614]"></span>
                <span class="w-2.5 h-2.5 rounded-[2px] bg-[#95B825]"></span>
                <span class="w-2.5 h-2.5 rounded-[2px] bg-[#D5FF40]"></span>
                <span>Banyak</span>
              </div>
            </div>
          </section>

          <!-- Milestone_Card -->
          <section class="h-auto rounded-[16px] bg-[#191917] border border-[#282824] px-5 py-4 flex flex-col shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
            <div class="pb-3 border-b border-[#262622] flex items-center justify-between gap-2 shrink-0">
              <h2 class="text-[13.5px] font-semibold text-white">Pencapaian Vokal</h2>
              <span class="px-2.5 py-0.5 rounded-[5px] bg-[#1F2605] text-[#D5FF40] text-[10.5px] font-semibold">
                {{ unlockedCount }} Diraih
              </span>
            </div>

            <div class="pt-3 flex flex-col gap-2">
              <div
                v-for="(item, idx) in achievements"
                :key="item.id"
                class="rounded-[10px] bg-[#131313] border border-[#262622] hover:border-[#D5FF40]/60 px-3.5 py-2.5 grid grid-cols-[22px_minmax(0,1fr)_auto] items-center gap-3.5 transition-colors"
              >
                <span
                  class="text-[11px] font-mono text-center tabular-nums"
                  :class="item.unlocked ? 'text-[#D5FF40]' : 'text-[#A1A1AA]'"
                >{{ String(idx + 1).padStart(2, '0') }}</span>

                <div class="min-w-0">
                  <div class="text-[12.5px] font-semibold truncate" :class="item.unlocked ? 'text-white' : 'text-[#A1A1AA]'">
                    {{ item.title }}
                  </div>
                  <div class="text-[10.5px] text-[#8E8E93] truncate">
                    {{ item.subtitle || (item.unlocked ? 'Target tercapai dari evaluasi vokal' : 'Selesaikan sesi latihan untuk membuka') }}
                  </div>
                </div>

                <div class="flex items-center gap-3 shrink-0">
                  <span
                    class="px-2.5 py-1 rounded-[6px] text-[10.5px] font-semibold tabular-nums"
                    :class="item.unlocked ? 'bg-[#1F2605] text-[#D5FF40]' : 'bg-[#191917] text-[#A1A1AA] border border-[#282824]'"
                  >
                    {{ item.badge }}
                  </span>
                  <span class="text-[11px] text-[#8E8E93] w-[68px] text-right tabular-nums">
                    {{ item.date_label }}
                  </span>
                </div>
              </div>
            </div>
          </section>
        </div>
      </main>
    </template>

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Profil Vokalis"
      page-subtitle="Identitas bio-akustik, rekaman terpilih, dan aktivitas latihan."
      @close="isNavOpen = false"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue';
import { useRoute } from 'vue-router';
import { api, getAuthenticatedAudioUrl } from '../api/client';
import { getAudioTake } from '../lib/audioStorage';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';

const route = useRoute();

const isNavOpen = ref(false);
const isLoading = ref(true);
const accessError = ref('');
const accessErrorTitle = ref('');
const shareCopied = ref(false);
const detectedBrowserMic = ref('');

const user = ref({ id: null, name: '', email: '', role: 'SINGER', tier: 'free' });
const profile = ref({
  username: '',
  institution: '',
  bio: '',
  lowest_note: 'C3',
  highest_note: 'A4',
  vocal_range_octaves: 1.8,
  voice_type: 'Tenore Lirico',
  favorite_genre: 'Pop dan Klasik',
  avatar_url: null,
  tuning_standard_hz: 440,
  input_device_label: '',
  preferred_sample_rate: 48000,
  is_public_profile: true,
});
const stats = ref({
  total_sessions: 0,
  avg_stability: 0,
  avg_accuracy: 0,
  current_streak_days: 0,
  longest_streak_days: 0,
  total_xp: 0,
  vocal_level: 1,
  level_badge: 'Pemula',
  resonance_balance: { chest_pct: 50, head_pct: 50 },
});
const featuredRecordings = ref([]);
const heatmap = ref({
  year: new Date().getFullYear(),
  daily_counts: {},
  total_year_sessions: 0,
  last_session_summary: 'Belum ada sesi latihan tercatat',
  hidden_by_privacy: false,
});
const achievements = ref([]);

const monthLabels = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agt', 'Sep', 'Okt', 'Nov', 'Des'];

const playingId = ref(null);
let activeAudioEl = null;
let activeObjectUrl = null;
let synthCtx = null;
let synthTimer = null;

const isPublicRoute = computed(() => route.name === 'public-profile' && !!route.params.handle);
const isOwnProfile = computed(() => !isPublicRoute.value);

const initials = computed(() => {
  const parts = (user.value.name || 'VS').trim().split(/\s+/);
  return parts.slice(0, 2).map((p) => p[0]?.toUpperCase() || '').join('') || 'VS';
});

const heroSubtitle = computed(() => {
  const parts = [];
  if (profile.value.institution) parts.push(profile.value.institution);
  if (profile.value.voice_type) parts.push(profile.value.voice_type);
  if (profile.value.lowest_note && profile.value.highest_note) {
    parts.push(`${profile.value.lowest_note} – ${profile.value.highest_note}`);
  } else {
    parts.push('Rentang Belum Diuji');
  }
  return parts.join(', ');
});

const resolvedBio = computed(() => {
  if (profile.value.bio && profile.value.bio.trim()) return profile.value.bio;
  const inst = profile.value.institution ? ` di ${profile.value.institution}` : '';
  if (!profile.value.voice_type && !profile.value.lowest_note) {
    return `Pengguna baru VocalSense AI${inst}. Selesaikan kalibrasi rentang vokal di Studio untuk mengaktifkan pemetaan biometrik lengkap.`;
  }
  const rangePart = (profile.value.lowest_note && profile.value.highest_note) ? `register ${profile.value.lowest_note}–${profile.value.highest_note}` : 'register vokal';
  return `Vokalis ${profile.value.voice_type || 'Aktif'}${inst}. Fokus pada presisi intonasi, stabilitas ${rangePart}, dan genre ${profile.value.favorite_genre || 'Pop dan Klasik'}.`;
});

const detectedAudioDevice = computed(() => {
  if (profile.value.input_device_label) return profile.value.input_device_label;
  if (detectedBrowserMic.value) return detectedBrowserMic.value;
  return 'Mikrofon Default Sistem';
});

const unlockedCount = computed(() => achievements.value.filter((a) => a.unlocked).length);

const heatmapWeeks = computed(() => {
  const yr = heatmap.value.year || new Date().getFullYear();
  const jan1 = new Date(Date.UTC(yr, 0, 1));
  const startOffset = (jan1.getUTCDay() + 6) % 7;
  const start = new Date(jan1);
  start.setUTCDate(start.getUTCDate() - startOffset);

  const counts = heatmap.value.daily_counts || {};
  const weeks = [];
  for (let w = 0; w < 52; w++) {
    const col = [];
    for (let d = 0; d < 7; d++) {
      const cur = new Date(start);
      cur.setUTCDate(start.getUTCDate() + w * 7 + d);
      const iso = cur.toISOString().slice(0, 10);
      col.push({ date: iso, count: counts[iso] || 0 });
    }
    weeks.push(col);
  }
  return weeks;
});

function cellColor(count) {
  if (!count) return '#1E1E1C';
  if (count === 1) return '#2A3309';
  if (count === 2) return '#536614';
  if (count === 3) return '#95B825';
  return '#D5FF40';
}

function formatDuration(sec) {
  const s = Math.max(0, Math.round(Number(sec) || 0));
  const mm = String(Math.floor(s / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}

function stopAudioPlayback() {
  if (activeAudioEl) {
    activeAudioEl.pause();
    activeAudioEl.src = '';
    activeAudioEl = null;
  }
  if (activeObjectUrl) {
    URL.revokeObjectURL(activeObjectUrl);
    activeObjectUrl = null;
  }
  if (synthTimer) {
    clearTimeout(synthTimer);
    synthTimer = null;
  }
  if (synthCtx) {
    synthCtx.close().catch(() => {});
    synthCtx = null;
  }
  playingId.value = null;
}

async function togglePlayRecording(rec) {
  if (playingId.value === rec.id) {
    stopAudioPlayback();
    return;
  }
  stopAudioPlayback();
  playingId.value = rec.id;

  try {
    if (rec.audio_url) {
      activeAudioEl = new Audio(getAuthenticatedAudioUrl(rec.audio_url));
      activeAudioEl.onended = () => stopAudioPlayback();
      activeAudioEl.onerror = () => playSynthFallback(rec);
      await activeAudioEl.play();
      return;
    }

    const blob = await getAudioTake(rec.id);
    if (blob) {
      activeObjectUrl = URL.createObjectURL(blob);
      activeAudioEl = new Audio(activeObjectUrl);
      activeAudioEl.onended = () => stopAudioPlayback();
      await activeAudioEl.play();
      return;
    }

    playSynthFallback(rec);
  } catch {
    playSynthFallback(rec);
  }
}

function playSynthFallback(rec) {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) {
      stopAudioPlayback();
      return;
    }
    synthCtx = new AudioCtx();
    const freq = Number(rec.peak_freq_hz) || 440;
    const osc = synthCtx.createOscillator();
    const gain = synthCtx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(freq, synthCtx.currentTime);
    gain.gain.setValueAtTime(0.001, synthCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.16, synthCtx.currentTime + 0.08);
    gain.gain.exponentialRampToValueAtTime(0.001, synthCtx.currentTime + 1.4);
    osc.connect(gain);
    gain.connect(synthCtx.destination);
    osc.start();
    osc.stop(synthCtx.currentTime + 1.45);
    synthTimer = setTimeout(() => stopAudioPlayback(), 1500);
  } catch {
    stopAudioPlayback();
  }
}

async function shareProfileLink() {
  const handle = profile.value.username || user.value.id;
  const url = `${window.location.origin}/p/${handle}`;
  try {
    await navigator.clipboard.writeText(url);
  } catch {}
  shareCopied.value = true;
  setTimeout(() => {
    shareCopied.value = false;
  }, 2200);
}

async function detectBrowserAudioDevice() {
  try {
    if (!navigator.mediaDevices?.enumerateDevices) return;
    const list = await navigator.mediaDevices.enumerateDevices();
    const mic = list.find((d) => d.kind === 'audioinput' && d.label);
    if (mic?.label) detectedBrowserMic.value = mic.label;
  } catch {}
}

async function loadProfile() {
  isLoading.value = true;
  accessError.value = '';
  accessErrorTitle.value = '';
  try {
    const data = isPublicRoute.value
      ? await api.getPublicProfile(String(route.params.handle))
      : await api.getProfile();

    if (data.user) user.value = data.user;
    if (data.profile) profile.value = { ...profile.value, ...data.profile };
    if (data.stats) stats.value = { ...stats.value, ...data.stats };
    featuredRecordings.value = Array.isArray(data.featured_recordings) ? data.featured_recordings : [];
    if (data.activity_heatmap) heatmap.value = { ...heatmap.value, ...data.activity_heatmap };
    achievements.value = Array.isArray(data.achievements) ? data.achievements : [];
  } catch (err) {
    if (err.status === 403) {
      accessErrorTitle.value = 'Profil Vokalis Privat';
      accessError.value = 'Pemilik profil ini mengatur visibilitas halaman sebagai privat.';
    } else {
      accessErrorTitle.value = 'Profil Tidak Ditemukan';
      accessError.value = err.message || 'Profil vokalis yang Anda cari tidak tersedia.';
    }
  } finally {
    isLoading.value = false;
  }
}

watch(() => route.fullPath, () => {
  stopAudioPlayback();
  loadProfile();
});

onMounted(() => {
  loadProfile();
  detectBrowserAudioDevice();
});

onUnmounted(() => {
  stopAudioPlayback();
});
</script>
