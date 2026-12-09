<script setup>
defineProps({
  variant: {
    type: String,
    default: 'primary', // 'primary', 'secondary', 'ghost', 'destructive', 'outline'
  },
  size: {
    type: String,
    default: 'md', // 'sm', 'md', 'lg', 'icon'
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  type: {
    type: String,
    default: 'button',
  },
});
</script>

<template>
  <button
    :type="type"
    :disabled="disabled"
    class="inline-flex items-center justify-center font-medium transition-[background-color,border-color,color,transform] duration-150 select-none focus:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40] disabled:opacity-40 disabled:pointer-events-none active:scale-[0.98]"
    :class="[
      // Size (4px grid, controls 8px radius)
      size === 'sm' && 'h-8 px-3 text-xs rounded-[8px] gap-1.5',
      size === 'md' && 'h-10 px-4 text-xs rounded-[8px] gap-2',
      size === 'lg' && 'h-11 px-6 text-sm rounded-[8px] gap-2',
      size === 'icon' && 'h-9 w-9 p-0 rounded-[8px]',

      // Variant
      variant === 'primary' && 'bg-[#D5FF40] hover:bg-[#c6f030] text-[#0E0E0D] font-semibold',
      variant === 'secondary' && 'bg-[#191917] hover:bg-[#22221F] text-white border border-white/[0.1] hover:border-white/[0.18]',
      variant === 'ghost' && 'bg-transparent hover:bg-[#191917] text-[#C4C7BA] hover:text-white',
      variant === 'destructive' && 'bg-[#EF4444]/15 hover:bg-[#EF4444]/25 text-[#FCA5A5] border border-[#EF4444]/30',
      variant === 'outline' && 'bg-transparent hover:bg-[#191917] text-white border border-white/[0.12] hover:border-white/[0.24]',
    ]"
  >
    <slot />
  </button>
</template>
