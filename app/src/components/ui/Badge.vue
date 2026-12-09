<script setup>
defineProps({
  variant: {
    type: String,
    default: 'default', // 'default', 'lime', 'success', 'warning', 'danger'
  },
  size: {
    type: String,
    default: 'md', // 'sm', 'md'
  },
});
</script>

<template>
  <span
    class="inline-flex items-center font-medium rounded-[6px] select-none"
    :class="[
      size === 'sm' && 'px-2 py-0.5 text-[10px] gap-1',
      size === 'md' && 'px-2.5 py-0.5 text-[11px] gap-1.5',

      variant === 'default' && 'bg-[#191917] text-[#C4C7BA] border border-white/[0.08]',
      variant === 'lime' && 'bg-[#1A2204] text-[#D5FF40] border border-[#3E520A] font-medium',
      variant === 'success' && 'bg-[#22C55E]/10 text-[#4ADE80] border border-[#22C55E]/25',
      variant === 'warning' && 'bg-[#F59E0B]/10 text-[#FBBF24] border border-[#F59E0B]/25',
      variant === 'danger' && 'bg-[#EF4444]/10 text-[#FCA5A5] border border-[#EF4444]/25',
    ]"
  >
    <slot />
  </span>
</template>
