<script setup>
defineProps({
  as: {
    type: String,
    default: 'div',
  },
  padding: {
    type: String,
    default: 'p-5',
  },
  elevated: {
    type: Boolean,
    default: false,
  },
});
</script>

<template>
  <component
    :is="as"
    class="border border-white/[0.08] rounded-[12px] transition-colors"
    :class="[
      elevated ? 'bg-[#191917]' : 'bg-[#141413]',
      padding
    ]"
  >
    <slot />
  </component>
</template>
