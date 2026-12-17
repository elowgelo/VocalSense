<template>
  <footer
    class="border-t border-white/[0.08] bg-[#0E0E0D] text-xs sm:text-sm text-[#A1A1AA] shrink-0"
    :class="compact ? 'py-5' : 'py-10'"
  >
    <div
      class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 flex flex-col md:flex-row md:items-center justify-between gap-4 md:gap-6"
    >
      <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
        <router-link
          to="/"
          class="inline-flex items-center gap-2.5 text-white hover:opacity-90 transition-opacity focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40] rounded-[6px]"
        >
          <img src="/favicon.svg" alt="VocalSense AI" class="w-6 h-6 object-contain shrink-0" />
          <span class="font-medium text-white">VocalSense AI</span>
        </router-link>
        <span class="text-[#52525B]" aria-hidden="true">/</span>
        <span>Workstation Analisis Vokal DSP</span>
        <span v-if="!compact" class="text-[#52525B] hidden sm:inline" aria-hidden="true">/</span>
        <span v-if="!compact" class="text-[#71717A] text-xs">&copy; {{ currentYear }}</span>
      </div>

      <nav aria-label="Navigasi footer" class="flex flex-wrap items-center gap-x-6 gap-y-2 text-[#C4C7BA]">
        <router-link
          v-for="link in footerLinks"
          :key="link.to"
          :to="link.to"
          class="hover:text-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40] rounded-[4px]"
        >
          {{ link.label }}
        </router-link>
      </nav>
    </div>
  </footer>
</template>

<script setup>
defineProps({
  compact: {
    type: Boolean,
    default: false,
  },
});

const currentYear = new Date().getFullYear();

const footerLinks = [
  { to: '/studio', label: 'Studio' },
  { to: '/tuner', label: 'Tuner' },
  { to: '/range-finder', label: 'Jangkauan Vokal' },
  { to: '/billing', label: 'Paket' },
  { to: '/terms', label: 'Syarat & Ketentuan' },
  { to: '/privacy', label: 'Privasi' },
  { to: '/refund', label: 'Refund' },
];
</script>
