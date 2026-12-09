<script setup>
defineProps({
  modelValue: {
    type: [String, Number],
    default: '',
  },
  type: {
    type: String,
    default: 'text',
  },
  placeholder: {
    type: String,
    default: '',
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  error: {
    type: String,
    default: '',
  },
});

defineEmits(['update:modelValue']);
</script>

<template>
  <div class="relative w-full">
    <input
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      @input="$emit('update:modelValue', $event.target.value)"
      class="w-full h-10 px-3.5 bg-[#141413] border text-white text-xs placeholder-[#71717A] rounded-[8px] transition-colors focus:outline-none disabled:opacity-40 disabled:cursor-not-allowed"
      :class="[
        error
          ? 'border-[#EF4444] focus:border-[#EF4444] focus:ring-1 focus:ring-[#EF4444]'
          : 'border-white/[0.1] focus:border-[#D5FF40] focus:ring-1 focus:ring-[#D5FF40]/20 hover:border-white/[0.18]'
      ]"
    />
    <p v-if="error" class="mt-1 text-[11px] text-[#EF4444] font-medium">{{ error }}</p>
  </div>
</template>
