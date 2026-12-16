<template>
  <div class="min-h-screen bg-paper text-ink">
    <RouterView />
  </div>
</template>

<script setup>
import { useTheme } from './composables/useTheme';

// Initialize theme listener and root DOM styling
useTheme();
</script>
