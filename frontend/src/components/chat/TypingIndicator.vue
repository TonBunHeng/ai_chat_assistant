<template>
  <div class="flex items-center gap-2.5 text-[14px] text-muted" role="status" aria-live="polite">
    <img src="/tourism_logo.png" alt="" class="w-6 h-6 object-contain shrink-0 bg-white rounded-md ring-1 ring-line" />
    <span>{{ isKhmer ? 'កំពុងគិត' : 'Thinking' }}</span>
    <span class="flex items-center gap-1" aria-hidden="true">
      <span class="w-1.5 h-1.5 rounded-full bg-saffron typing-dot"></span>
      <span class="w-1.5 h-1.5 rounded-full bg-saffron typing-dot"></span>
      <span class="w-1.5 h-1.5 rounded-full bg-saffron typing-dot"></span>
    </span>
  </div>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  language: {
    type: String,
    default: 'en',
  },
});

const isKhmer = computed(() => props.language === 'km');
</script>
