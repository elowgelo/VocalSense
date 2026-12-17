<template>
  <img
    v-if="src && !hasError"
    :src="src"
    :alt="alt"
    :class="imgClass"
    @error="hasError = true"
  />
  <span v-else>{{ initials }}</span>
</template>

<script setup>
import { ref, watch } from 'vue';

const props = defineProps({
  src: {
    type: String,
    default: null,
  },
  alt: {
    type: String,
    default: 'Pengguna',
  },
  initials: {
    type: String,
    default: 'VS',
  },
  imgClass: {
    type: String,
    default: 'w-full h-full object-cover',
  },
});

const hasError = ref(false);

watch(
  () => props.src,
  () => {
    hasError.value = false;
  }
);
</script>
