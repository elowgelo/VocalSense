<template>
  <div class="app-layout min-h-screen bg-[#0E0E0D] text-white relative">
    <!-- ─── Global Top Route Progress Bar ─── -->
    <div
      v-show="isRouteLoading || routeProgress > 0"
      class="fixed top-0 left-0 right-0 z-[9999] pointer-events-none transition-opacity duration-300"
      :class="{ 'opacity-0': !isRouteLoading && routeProgress >= 100, 'opacity-100': isRouteLoading || routeProgress < 100 }"
      aria-hidden="true"
    >
      <div class="relative h-[2px] w-full bg-transparent overflow-hidden">
        <div
          class="h-full bg-[#D5FF40] transition-[width] ease-out duration-150"
          :style="{ width: `${routeProgress}%` }"
        ></div>
      </div>
    </div>

    <!-- ─── Route View with Clean Cross-Fade Transition ─── -->
    <router-view v-slot="{ Component }">
      <transition name="page-fade" mode="out-in">
        <component :is="Component" />
      </transition>
    </router-view>
  </div>
</template>

<script setup>
import { onMounted } from 'vue';
import { api, getToken, getStoredUser, setStoredUser } from './api/client';
import { isRouteLoading, routeProgress } from './router';

onMounted(async () => {
  if (!getToken()) return;
  try {
    const res = await api.getMe();
    const u = res?.user || res;
    if (u?.id) {
      const stored = getStoredUser() || {};
      setStoredUser({ ...stored, ...u });
      window.dispatchEvent(new Event('auth-change'));
    }
  } catch {}
});
</script>

<style>
.app-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

/* ─── Global Page Cross-Fade (Zero layout shift, 100% composite opacity) ─── */
.page-fade-enter-active,
.page-fade-leave-active {
  transition: opacity 0.12s cubic-bezier(0.16, 1, 0.3, 1);
}

.page-fade-enter-from,
.page-fade-leave-to {
  opacity: 0;
}
</style>
