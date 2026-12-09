<script setup>
defineProps({
  items: {
    type: Array,
    required: true, // Array of { id: string, label: string, icon?: string }
  },
  modelValue: {
    type: String,
    required: true,
  },
});

defineEmits(['update:modelValue']);
</script>

<template>
  <div class="inline-flex items-center p-1 bg-[#141413] border border-white/[0.08] rounded-[8px] gap-1">
    <button
      v-for="item in items"
      :key="item.id"
      type="button"
      @click="$emit('update:modelValue', item.id)"
      class="px-3.5 py-1.5 text-xs font-medium rounded-[4px] transition-colors select-none cursor-pointer"
      :class="[
        modelValue === item.id
          ? 'bg-[#191917] text-white border border-white/[0.1]'
          : 'border border-transparent text-[#A1A1AA] hover:text-white hover:bg-[#191917]/50'
      ]"
    >
      {{ item.label }}
    </button>
  </div>
</template>
