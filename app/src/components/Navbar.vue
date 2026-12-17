<template>
  <header class="sticky top-0 z-50 w-full border-b border-white/[0.08] bg-[#0E0E0D]/92 backdrop-blur-md select-none">
    <nav aria-label="Navigasi utama" class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 h-16 flex items-center justify-between gap-4">
      <!-- Left: Brand + Primary Navigation Links -->
      <div class="flex items-center gap-5 lg:gap-6 min-w-0">
        <router-link
          to="/"
          class="flex items-center gap-2.5 text-white hover:opacity-90 transition-opacity shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40] rounded-[8px]"
          title="Beranda VocalSense AI"
        >
          <img src="/favicon.svg" alt="VocalSense AI" class="w-7 h-7 object-contain shrink-0" />
          <span class="font-medium text-[15px] text-white">
            VocalSense AI
          </span>
        </router-link>

        <span class="hidden lg:block w-px h-4 bg-white/[0.1]" aria-hidden="true"></span>

        <!-- Primary Navigation Destinations -->
        <div class="hidden lg:flex items-center gap-1.5 text-[13px]">
          <router-link
            v-for="item in navLinks"
            :key="item.to"
            :to="item.to"
            class="h-9 px-3.5 rounded-[8px] flex items-center transition-colors border whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            :class="isNavActive(item.to)
              ? 'bg-[#191917] border-white/[0.12] text-[#D5FF40] font-medium'
              : 'border-transparent text-[#C4C7BA] hover:text-white hover:bg-[#191917] font-medium'"
          >
            {{ item.label }}
          </router-link>

          <router-link
            v-if="isAdmin"
            to="/admin"
            class="h-9 px-3 rounded-[8px] flex items-center gap-1.5 transition-colors border text-xs font-medium whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            :class="isNavActive('/admin')
              ? 'bg-[#D5FF40] border-[#D5FF40] text-[#0E0E0D] font-semibold'
              : 'border-white/[0.1] bg-[#191917] text-[#C4C7BA] hover:text-white hover:border-white/[0.18]'"
          >
            <span class="material-symbols-rounded text-[16px]">admin_panel_settings</span>
            <span>Admin</span>
          </router-link>
        </div>
      </div>

      <!-- Right: Account / Auth -->
      <div class="flex items-center gap-2 shrink-0">
        <template v-if="user">
          <router-link
            to="/billing"
            class="hidden lg:inline-flex items-center h-9 px-3 rounded-[8px] bg-[#141413] border border-white/[0.08] hover:border-white/[0.16] text-xs font-medium text-[#C4C7BA] hover:text-white transition-colors whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
          >
            {{ tierLabel }}
          </router-link>

          <router-link
            to="/profile"
            class="w-9 h-9 rounded-full bg-[#191917] border border-white/[0.12] hover:border-white/[0.24] flex items-center justify-center text-xs font-medium text-[#D5FF40] transition-colors overflow-hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            :title="`Profil: ${user.name || 'Pengguna'}`"
          >
            <img v-if="user?.avatar_url" :src="user.avatar_url" :alt="user.name" class="w-full h-full object-cover" />
            <span v-else>{{ userInitials }}</span>
          </router-link>

          <button
            type="button"
            class="hidden lg:inline-flex items-center h-9 px-3 rounded-[8px] text-xs font-medium text-[#A1A1AA] hover:text-white hover:bg-[#191917] transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            @click="handleLogout"
          >
            Keluar
          </button>
        </template>

        <template v-else>
          <router-link
            to="/login"
            class="hidden sm:flex h-9 px-3 rounded-[8px] items-center text-xs font-medium text-[#C4C7BA] hover:text-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
          >
            Masuk
          </router-link>
          <router-link
            to="/register"
            class="h-9 px-3.5 sm:px-4 rounded-[8px] flex items-center text-xs font-semibold text-[#0E0E0D] bg-[#D5FF40] hover:bg-[#c6f030] transition-[background-color,transform] duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
          >
            Daftar
          </router-link>
        </template>

        <!-- Mobile / Tablet Menu Toggle -->
        <button
          type="button"
          class="lg:hidden w-11 h-11 rounded-[8px] text-[#D4D6CC] hover:text-white hover:bg-[#191917] border border-[#282824] flex items-center justify-center transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
          @click="mobileOpen = !mobileOpen"
          :aria-expanded="mobileOpen"
          aria-label="Buka menu navigasi"
        >
          <span class="material-symbols-rounded text-[20px]">{{ mobileOpen ? 'close' : 'menu' }}</span>
        </button>
      </div>
    </nav>

    <!-- Mobile / Tablet Navigation Drawer -->
    <Transition name="nav-accordion">
      <div
        v-if="mobileOpen"
        class="lg:hidden border-t border-[#242421] bg-[#141413] px-4 py-4 space-y-1.5 font-['Poppins'] text-sm"
      >
        <router-link
          v-for="item in navLinks"
          :key="item.to"
          :to="item.to"
          class="flex items-center justify-between min-h-[44px] px-3.5 rounded-[8px] transition-colors"
          :class="isNavActive(item.to) ? 'bg-[#191917] text-[#D5FF40] font-semibold border border-[#3E520A]' : 'text-[#D4D6CC] hover:text-white hover:bg-[#191917]'"
          @click="mobileOpen = false"
        >
          <span>{{ item.label }}</span>
          <span class="material-symbols-rounded text-[16px] opacity-60">chevron_right</span>
        </router-link>

        <router-link
          v-if="isAdmin"
          to="/admin"
          class="flex items-center justify-between min-h-[44px] px-3.5 rounded-[8px] text-[#D5FF40] hover:bg-[#191917] font-medium"
          @click="mobileOpen = false"
        >
          <span>Panel Admin</span>
          <span class="material-symbols-rounded text-[16px]">admin_panel_settings</span>
        </router-link>

        <div class="pt-2 mt-2 border-t border-[#242421] space-y-1.5">
          <template v-if="user">
            <router-link
              to="/billing"
              class="flex items-center justify-between min-h-[44px] px-3.5 rounded-[8px] text-xs text-[#C4C7BA] hover:text-white hover:bg-[#191917] font-medium"
              @click="mobileOpen = false"
            >
              <span>Paket &amp; Tagihan</span>
              <span class="px-2 py-0.5 rounded-[4px] bg-[#1A2204] border border-[#3E520A] text-[#D5FF40] text-[11px]">{{ tierLabel }}</span>
            </router-link>
            <div class="flex items-center justify-between min-h-[44px] px-3.5">
              <router-link to="/profile" class="text-xs text-white hover:text-[#D5FF40] font-medium" @click="mobileOpen = false">
                Profil: {{ user.name || 'Pengguna' }}
              </router-link>
              <button type="button" class="min-h-[44px] px-2 text-xs text-[#FCA5A5] font-medium cursor-pointer" @click="handleLogout">
                Keluar
              </button>
            </div>
          </template>
          <template v-else>
            <div class="grid grid-cols-2 gap-2 pt-1">
              <router-link
                to="/login"
                class="min-h-[44px] flex items-center justify-center text-xs border border-[#282824] rounded-[8px] text-white"
                @click="mobileOpen = false"
              >
                Masuk
              </router-link>
              <router-link
                to="/register"
                class="min-h-[44px] flex items-center justify-center text-xs bg-[#D5FF40] text-[#0E0E0D] rounded-[8px] font-semibold"
                @click="mobileOpen = false"
              >
                Daftar
              </router-link>
            </div>
          </template>
        </div>
      </div>
    </Transition>
  </header>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { api, getStoredUser } from '../api/client';

const route = useRoute();
const router = useRouter();
const user = ref(null);
const mobileOpen = ref(false);

const navLinks = [
  { to: '/', label: 'Beranda' },
  { to: '/studio', label: 'Studio' },
  { to: '/tuner', label: 'Tuner' },
  { to: '/range-finder', label: 'Jangkauan Vokal' },
];

function isNavActive(path) {
  if (path === '/') return route.path === '/';
  return route.path === path || route.path.startsWith(`${path}/`);
}

const isAdmin = computed(() => {
  const r = (user.value?.role || '').toUpperCase();
  return r === 'SUPERADMIN' || r === 'ADMIN';
});

const userInitials = computed(() => {
  const name = user.value?.name?.trim() || user.value?.email?.split('@')[0] || '';
  if (!name) return 'VS';
  const parts = name.split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }
  return name.slice(0, 2).toUpperCase();
});

const tierLabel = computed(() => {
  const t = (user.value?.tier || 'free').toLowerCase();
  if (t === 'pro') return 'Pro Studio';
  if (t === 'premium' || t === 'konservatori') return 'Conservatory Master';
  return 'Paket Free';
});

function syncUser() {
  user.value = getStoredUser();
}

function handleNavKeydown(e) {
  if (e.key === 'Escape' && mobileOpen.value) {
    mobileOpen.value = false;
  }
}

onMounted(() => {
  syncUser();
  window.addEventListener('storage', syncUser);
  window.addEventListener('auth-change', syncUser);
  window.addEventListener('keydown', handleNavKeydown);
});

onUnmounted(() => {
  window.removeEventListener('storage', syncUser);
  window.removeEventListener('auth-change', syncUser);
  window.removeEventListener('keydown', handleNavKeydown);
});

async function handleLogout() {
  try {
    await api.logout();
  } catch {
    // ignore
  }
  user.value = null;
  mobileOpen.value = false;
  router.push('/login');
}
</script>

<style scoped>
.nav-accordion-enter-active,
.nav-accordion-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.nav-accordion-enter-from,
.nav-accordion-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
