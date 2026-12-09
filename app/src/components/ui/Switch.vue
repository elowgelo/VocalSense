<script setup>
defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  label: {
    type: String,
    default: '',
  },
});

defineEmits(['update:modelValue']);
</script>

<template>
  <label class="inline-flex items-center gap-3 cursor-pointer select-none" :class="{ 'opacity-40 cursor-not-allowed': disabled }">
    <button
      type="button"
      role="switch"
      :aria-checked="modelValue"
      :disabled="disabled"
      @click="$emit('update:modelValue', !modelValue)"
      class="relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors focus:outline-none border border-[#282824]"
      :class="modelValue ? 'bg-[#D5FF40]' : 'bg-[#191917]'"
    >
      <span
        class="inline-block h-3.5 w-3.5 transform rounded-full transition-transform"
        :class="[
          modelValue ? 'translate-x-4 bg-[#0F0F0F]' : 'translate-x-0.5 bg-[#C0C2B8]'
        ]"
      />
    </button>
    <span v-if="label" class="text-xs text-[#C0C2B8] font-medium">{{ label }}</span>
  </label>
</template>
