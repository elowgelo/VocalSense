<template>
  <nav class="sticky top-0 z-50 w-full border-b border-white/[0.08] bg-[#0E0E0D]/92 backdrop-blur-md select-none">
    <div class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 h-16 flex items-center justify-between gap-4">
      <!-- Left: Brand + Single Studio Nav Link -->
      <div class="flex items-center gap-6">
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

        <span class="hidden sm:block w-px h-4 bg-white/[0.1]" aria-hidden="true"></span>

        <!-- Single Navigation Destination: Studio -->
        <div class="hidden sm:flex items-center gap-2 text-[13px]">
          <router-link
            to="/studio"
            class="h-9 px-4 rounded-[8px] flex items-center transition-colors border focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            :class="$route.path.startsWith('/studio')
              ? 'bg-[#191917] border-white/[0.12] text-[#D5FF40] font-medium'
              : 'border-transparent text-[#C4C7BA] hover:text-white hover:bg-[#191917] font-medium'"
          >
            Studio
          </router-link>

          <router-link
            v-if="isAdmin"
            to="/admin"
            class="h-9 px-3 rounded-[8px] flex items-center gap-1.5 transition-colors border text-xs font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            :class="$route.path.startsWith('/admin')
              ? 'bg-[#D5FF40] border-[#D5FF40] text-[#0E0E0D] font-semibold'
              : 'border-white/[0.1] bg-[#191917] text-[#C4C7BA] hover:text-white hover:border-white/[0.18]'"
          >
            <span class="material-symbols-rounded text-[16px]">admin_panel_settings</span>
            <span>Admin</span>
          </router-link>
        </div>
      </div>

      <!-- Right: Account / Auth -->
      <div class="flex items-center gap-2">
        <template v-if="user">
          <router-link
            to="/billing"
            class="hidden md:inline-flex items-center h-9 px-3 rounded-[8px] bg-[#141413] border border-white/[0.08] hover:border-white/[0.16] text-xs font-medium text-[#C4C7BA] hover:text-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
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
            class="hidden sm:inline-flex items-center h-9 px-3 rounded-[8px] text-xs font-medium text-[#A1A1AA] hover:text-white hover:bg-[#191917] transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            @click="handleLogout"
          >
            Keluar
          </button>
        </template>

        <template v-else>
          <router-link
            to="/login"
            class="h-9 px-3 rounded-[8px] flex items-center text-xs font-medium text-[#C4C7BA] hover:text-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
          >
            Masuk
          </router-link>
          <router-link
            to="/register"
            class="h-9 px-4 rounded-[8px] flex items-center text-xs font-semibold text-[#0E0E0D] bg-[#D5FF40] hover:bg-[#c6f030] transition-[background-color,transform] duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
          >
            Daftar
          </router-link>
        </template>

        <!-- Mobile Menu Toggle -->
        <button
          type="button"
          class="sm:hidden w-11 h-11 rounded-[8px] text-[#D4D6CC] hover:text-white hover:bg-[#191917] border border-[#282824] flex items-center justify-center transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
          @click="mobileOpen = !mobileOpen"
          :aria-expanded="mobileOpen"
          aria-label="Buka menu navigasi"
        >
          <span class="material-symbols-rounded text-[20px]">{{ mobileOpen ? 'close' : 'menu' }}</span>
        </button>
      </div>
    </div>

    <!-- Mobile Drawer (Studio + Auth only) -->
    <Transition name="nav-accordion">
      <div
        v-if="mobileOpen"
        class="sm:hidden border-t border-[#242421] bg-[#141413] px-4 py-4 space-y-2 font-['Poppins'] text-sm"
      >
        <router-link
          to="/studio"
          class="flex items-center justify-between min-h-[44px] px-3.5 rounded-[8px] transition-colors"
          :class="$route.path.startsWith('/studio') ? 'bg-[#191917] text-[#D5FF40] font-semibold border border-[#D5FF40]' : 'text-[#D4D6CC] hover:text-white hover:bg-[#191917]'"
          @click="mobileOpen = false"
        >
          <span>Studio</span>
        </router-link>

        <router-link
          v-if="isAdmin"
          to="/admin"
          class="flex items-center justify-between min-h-[44px] px-3.5 rounded-[8px] text-[#D5FF40] hover:bg-[#191917] font-medium"
          @click="mobileOpen = false"
        >
          <span>Panel Admin</span>
        </router-link>

        <div class="pt-2 border-t border-[#242421]">
          <template v-if="user">
            <div class="flex items-center justify-between min-h-[44px] px-2">
              <router-link to="/profile" class="text-xs text-white hover:text-[#D5FF40] font-medium" @click="mobileOpen = false">
                {{ user.name || 'Pengguna' }} ({{ tierLabel }})
              </router-link>
              <button type="button" class="min-h-[44px] px-2 text-xs text-[#FCA5A5] font-medium" @click="handleLogout">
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
  </nav>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { api, getStoredUser } from '../api/client';

const router = useRouter();
const user = ref(null);
const mobileOpen = ref(false);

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
