<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div
        v-if="open"
        class="fixed inset-0 z-[80] flex items-start p-3 sm:p-4 bg-black/70 backdrop-blur-sm font-['Poppins'] select-none"
        @click.self="$emit('close')"
      >
        <div
          data-testid="studio-burger-drawer"
          class="drawer-panel w-[380px] max-w-full h-[calc(100vh-24px)] sm:h-[calc(100vh-32px)] bg-[#141413] border border-[#282824] rounded-[10px] p-4 sm:p-5 shadow-2xl flex flex-col justify-between text-xs overflow-hidden"
        >
        <!-- Top Section -->
        <div class="flex flex-col gap-2.5 min-h-0 overflow-y-auto pr-0.5">
          <div class="flex items-center justify-between pb-2.5 border-b border-[#282824] shrink-0">
            <div class="flex items-center gap-2.5">
              <div class="w-7 h-7 rounded-[6px] bg-[#1A2204] border border-[#3E520A] flex items-center justify-center font-bold text-[#D5FF40]">
                VS
              </div>
              <div>
                <div class="font-bold text-white text-xs">Menu Studio</div>
                <div class="text-[10px] text-[#A1A1AA]">Navigasi dan Pintasan</div>
              </div>
            </div>
            <button
              type="button"
              class="h-7 px-2.5 rounded-[4px] bg-[#191917] border border-[#282824] hover:text-white text-[#A1A1AA] text-[11px] font-medium flex items-center gap-1.5 cursor-pointer transition-colors focus-visible:ring-2 focus-visible:ring-[#D5FF40] focus-visible:outline-none"
              @click="$emit('close')"
              aria-label="Tutup Menu"
            >
              <span>Tutup</span>
              <span class="material-symbols-rounded text-[14px]">close</span>
            </button>
          </div>

          <div class="p-2.5 bg-[#191917] border border-[#282824] rounded-[6px] space-y-1 shrink-0">
            <div class="flex items-center justify-between text-[10px]">
              <span class="flex items-center gap-1.5 text-[#D5FF40] font-semibold">
                <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40]"></span>
                Alat Vokal Aktif
              </span>
              <span class="text-[#A1A1AA]">{{ statusBadge }}</span>
            </div>
            <div class="font-bold text-white text-xs truncate">{{ pageTitle }}</div>
            <p class="text-[10px] text-[#A1A1AA] truncate">{{ pageSubtitle }}</p>
          </div>

          <!-- Nav Items -->
          <div class="flex flex-col gap-1.5 pt-1">
            <div class="text-[10px] font-bold text-[#A1A1AA] tracking-wider mb-0.5">Navigasi Aplikasi</div>

            <router-link
              v-for="item in navLinks"
              :key="item.to"
              :to="item.to"
              class="p-2 rounded-[6px] border flex items-center justify-between gap-2 transition-colors focus-visible:ring-2 focus-visible:ring-[#D5FF40] focus-visible:outline-none"
              :class="isActive(item.to)
                ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]'
                : 'bg-[#191917] border-[#282824] hover:border-[#3E520A] text-white'"
              @click="$emit('close')"
            >
              <div class="min-w-0">
                <div class="font-bold text-xs truncate" :class="isActive(item.to) ? 'text-[#D5FF40]' : 'text-white'">
                  {{ item.title }}
                </div>
                <div class="text-[10px] truncate" :class="isActive(item.to) ? 'text-[#A1A1AA]' : 'text-[#A1A1AA]'">
                  {{ item.desc }}
                </div>
              </div>
              <span
                class="material-symbols-rounded text-[16px] shrink-0"
                :class="isActive(item.to) ? 'text-[#D5FF40]' : 'text-[#A1A1AA]'"
              >chevron_right</span>
            </router-link>

            <button
              type="button"
              class="p-2 rounded-[6px] bg-[#191917] border border-[#282824] hover:border-[#3E520A] text-white flex items-center justify-between gap-2 text-left cursor-pointer transition-colors"
              @click="handleOpenSolfeggio"
            >
              <div class="min-w-0">
                <div class="font-bold text-xs text-white truncate">Katalog Latihan Solfeggio</div>
                <div class="text-[10px] text-[#A1A1AA] truncate">6 modul terpandu Listen-then-Sing</div>
              </div>
              <span class="material-symbols-rounded text-[16px] text-[#A1A1AA] shrink-0">chevron_right</span>
            </button>

            <div v-if="isAdmin" class="flex flex-col gap-1.5 pt-2 mt-1 border-t border-[#282824]">
              <div class="text-[10px] font-bold text-[#D5FF40] tracking-wider">
                Panel Administrator
              </div>
              <router-link
                to="/admin"
                data-testid="studio-menu-admin-link"
                class="p-2.5 rounded-[6px] border flex items-center justify-between gap-2 transition-colors"
                :class="isActive('/admin')
                  ? 'bg-[#D5FF40] border-[#D5FF40] text-[#0F0F0F]'
                  : 'bg-[#1A2204] border-[#3E520A] hover:border-[#D5FF40] text-[#D5FF40]'"
                @click="$emit('close')"
              >
                <div class="min-w-0">
                  <div class="font-bold text-xs truncate" :class="isActive('/admin') ? 'text-[#0F0F0F]' : 'text-[#D5FF40]'">
                    Panel Administrator
                  </div>
                  <div class="text-[10px] truncate" :class="isActive('/admin') ? 'text-[#191917]/80' : 'text-[#C4C7BA]'">
                    Manajemen pengguna, analitik, dan sistem AI
                  </div>
                </div>
                <span class="material-symbols-rounded text-[16px] shrink-0">shield</span>
              </router-link>
            </div>
          </div>
        </div>

        <!-- Bottom User Info -->
        <div class="pt-3 border-t border-[#282824] space-y-2 shrink-0">
          <div v-if="user" class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2.5 min-w-0">
              <div class="w-7 h-7 rounded-full bg-[#282824] border border-[#3F3F3E] flex items-center justify-center text-[10px] font-bold text-[#D5FF40] shrink-0 overflow-hidden">
                <img v-if="user?.avatar_url" :src="user.avatar_url" :alt="user.name" class="w-full h-full object-cover rounded-full" />
                <span v-else>{{ initials }}</span>
              </div>
              <div class="min-w-0">
                <div class="text-xs font-bold text-white truncate">{{ user.name || 'Vokalis VocalSense' }}</div>
                <div class="text-[10px] text-[#A1A1AA] truncate">
                  {{ user.email ? `${user.email} • ${tierLabel}` : tierLabel }}
                </div>
              </div>
            </div>
            <button
              type="button"
              @click="handleLogout"
              class="h-6 px-2.5 rounded-[4px] bg-[#191917] border border-[#282824] hover:border-[#EF4444] text-[#A1A1AA] hover:text-[#EF4444] text-[10px] font-medium cursor-pointer transition-colors shrink-0"
            >
              Keluar
            </button>
          </div>
          <div v-else class="flex items-center justify-between">
            <div class="min-w-0">
              <div class="text-xs font-bold text-white">Mode Tamu</div>
              <div class="text-[10px] text-[#A1A1AA]">Masuk untuk simpan riwayat dan progres</div>
            </div>
            <router-link
              to="/login"
              class="h-7 px-3 rounded-[6px] bg-[#D5FF40] text-[#191917] text-[11px] font-semibold flex items-center shrink-0"
              @click="$emit('close')"
            >
              Masuk
            </router-link>
          </div>
        </div>
      </div>
    </div>
  </Transition>
</Teleport>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { api, clearAuth, getStoredUser, isAdminUser } from '../api/client';

const props = defineProps({
  open: { type: Boolean, default: false },
  pageTitle: { type: String, default: 'VocalSense Studio' },
  pageSubtitle: { type: String, default: 'Navigasi cepat workstation vokal.' },
  statusBadge: { type: String, default: 'Cloud Sync Aktif' },
  hasLocalCatalog: { type: Boolean, default: false },
});

const emit = defineEmits(['close', 'open-solfeggio']);
const route = useRoute();
const router = useRouter();

const user = ref(getStoredUser());
function syncUser() {
  user.value = getStoredUser();
}
watch(() => props.open, (isOpen) => {
  if (isOpen) syncUser();
});
function handleKeydown(e) {
  if (e.key === 'Escape' && props.open) {
    emit('close');
  }
}

onMounted(() => {
  syncUser();
  window.addEventListener('auth-change', syncUser);
  window.addEventListener('storage', syncUser);
  window.addEventListener('keydown', handleKeydown);
});
onUnmounted(() => {
  window.removeEventListener('auth-change', syncUser);
  window.removeEventListener('storage', syncUser);
  window.removeEventListener('keydown', handleKeydown);
});

const isAdmin = computed(() => isAdminUser(user.value));

const initials = computed(() => {
  const name = user.value?.name || 'VS';
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return name.slice(0, 2).toUpperCase();
});

const tierLabel = computed(() => {
  const t = (user.value?.tier || 'free').toLowerCase();
  if (t === 'pro') return 'Pro Vokal';
  if (t === 'premium') return 'Premium Konservatori';
  return 'Paket Gratis';
});

const navLinks = [
  { to: '/', title: 'Beranda Utama', desc: 'Ringkasan vokal, statistik, dan materi' },
  { to: '/studio', title: 'Studio Rekam Vokal', desc: 'Perekaman nada langsung, piano roll, dan metronom' },
  { to: '/tuner', title: 'Chromatic Tuner', desc: 'Penyeteman vokal 440/432 Hz dan deviasi nada' },
  { to: '/range-finder', title: 'Uji Jangkauan Vokal', desc: 'Uji rentang nada dan klasifikasi vokal' },
  { to: '/report', title: 'Rapor Diagnostik Vokal', desc: 'Sertifikat resmi dan evaluasi 5 pilar' },
  { to: '/analytics', title: 'Analitik Vokal dan Riwayat Progres', desc: 'Arsip rekaman, formant, dan kurva intonasi' },
  { to: '/curriculum', title: 'Kurikulum AI dan Tugas Latihan', desc: 'Rencana latihan harian dari Maestro AI' },
  { to: '/profile', title: 'Profil Vokalis dan Paket', desc: 'Karakter vokal dan status paket' },
  { to: '/settings', title: 'Pengaturan Studio', desc: 'Profil, keamanan 2FA, audio, dan privasi' },
];

function isActive(path) {
  if (path === '/') return route.path === '/';
  if (path === '/analytics') {
    return (
      route.path === '/analytics' ||
      route.path.startsWith('/analytics/') ||
      route.path === '/vocal-range' ||
      route.path.startsWith('/vocal-range/') ||
      route.path === '/comparison' ||
      route.path.startsWith('/comparison/')
    );
  }
  if (path === '/profile') {
    return (
      route.path === '/profile' ||
      route.path.startsWith('/profile/') ||
      route.path.startsWith('/p/')
    );
  }
  return route.path === path || route.path.startsWith(`${path}/`);
}

function handleOpenSolfeggio() {
  emit('close');
  if (props.hasLocalCatalog) {
    emit('open-solfeggio');
  } else {
    router.push({ path: '/studio', query: { catalog: '1' } });
  }
}

async function handleLogout() {
  try {
    await api.logout();
  } catch {}
  clearAuth();
  emit('close');
  router.push('/login');
}
</script>

<style scoped>
/* Backdrop Fade */
.drawer-fade-enter-active,
.drawer-fade-leave-active {
  transition: opacity 0.22s cubic-bezier(0.16, 1, 0.3, 1);
}

.drawer-fade-enter-from,
.drawer-fade-leave-to {
  opacity: 0;
}

/* Inner Panel Slide & Scale */
.drawer-fade-enter-active .drawer-panel {
  transition: transform 0.24s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.22s cubic-bezier(0.16, 1, 0.3, 1);
}

.drawer-fade-leave-active .drawer-panel {
  transition: transform 0.18s cubic-bezier(0.4, 0, 1, 1), opacity 0.18s ease-in;
}

.drawer-fade-enter-from .drawer-panel {
  transform: translateX(-32px) scale(0.96);
  opacity: 0;
}

.drawer-fade-leave-to .drawer-panel {
  transform: translateX(-24px) scale(0.98);
  opacity: 0;
}
</style>
