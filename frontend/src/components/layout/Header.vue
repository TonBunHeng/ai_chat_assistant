<template>
  <header class="h-14 shrink-0 bg-paper/90 backdrop-blur-md border-b border-line sticky top-0 z-30">
    <div class="h-full w-full px-3 sm:px-4 flex items-center justify-between gap-2">

      <!-- Left: sidebar toggle and wordmark -->
      <div class="flex items-center gap-1.5 sm:gap-3 min-w-0">
        <button
          type="button"
          @click="$emit('toggle-sidebar')"
          class="w-9 h-9 rounded-lg flex items-center justify-center text-muted hover:text-ink hover:bg-sunken transition-colors cursor-pointer shrink-0"
          :aria-label="sidebarLabel"
          :title="sidebarLabel"
        >
          <PanelLeftClose v-if="sidebarOpen" :size="18" />
          <PanelLeftOpen v-else :size="18" />
        </button>

        <a href="/" class="flex items-center gap-2 min-w-0 rounded-md" @click.prevent="$emit('new-chat')">
          <img src="/tourism_logo.png" alt="" class="w-8 h-8 object-contain shrink-0 bg-white rounded-md ring-1 ring-line" />
          <span class="font-display text-[22px] leading-none pt-1 tracking-wide text-accent truncate">
            AngkorVers
          </span>
        </a>
      </div>

      <!-- Right: language, theme, settings -->
      <div class="flex items-center gap-1.5 sm:gap-2 shrink-0">
        <!-- Language: shows which one is active, and switches on click -->
        <div
          role="group"
          :aria-label="isKhmer ? 'ភាសា' : 'Language'"
          class="h-9 p-0.5 rounded-lg bg-sunken border border-line flex items-center text-[13px] font-semibold"
        >
          <button
            v-for="opt in languages"
            :key="opt.code"
            type="button"
            @click="language !== opt.code && $emit('toggle-language')"
            :aria-pressed="language === opt.code"
            :lang="opt.code"
            :class="[
              'h-full px-2.5 rounded-md transition-colors cursor-pointer',
              language === opt.code
                ? 'bg-surface text-ink shadow-2xs'
                : 'text-muted hover:text-ink'
            ]"
          >
            {{ opt.label }}
          </button>
        </div>

        <button
          type="button"
          @click="toggleTheme"
          class="w-9 h-9 rounded-lg flex items-center justify-center text-muted hover:text-ink hover:bg-sunken transition-colors cursor-pointer"
          :aria-label="themeLabel"
          :title="themeLabel"
        >
          <Sun v-if="isDarkMode" :size="17" />
          <Moon v-else :size="17" />
        </button>

        <button
          type="button"
          @click="$emit('open-settings')"
          class="hidden sm:flex w-9 h-9 rounded-lg items-center justify-center text-muted hover:text-ink hover:bg-sunken transition-colors cursor-pointer"
          :aria-label="isKhmer ? 'ការកំណត់' : 'Settings'"
          :title="isKhmer ? 'ការកំណត់' : 'Settings'"
        >
          <Settings :size="17" />
        </button>
      </div>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue';
import { PanelLeftOpen, PanelLeftClose, Settings, Sun, Moon } from 'lucide-vue-next';
import { useTheme } from '../../composables/useTheme';

const props = defineProps({
  sidebarOpen: {
    type: Boolean,
    default: true,
  },
  language: {
    type: String,
    default: 'en',
  },
});

defineEmits(['toggle-sidebar', 'new-chat', 'open-settings', 'toggle-language']);

const { isDarkMode, toggleTheme } = useTheme();

const languages = [
  { code: 'en', label: 'EN' },
  { code: 'km', label: 'ខ្មែរ' },
];

const isKhmer = computed(() => props.language === 'km');

const sidebarLabel = computed(() =>
  props.sidebarOpen
    ? (isKhmer.value ? 'បិទបញ្ជីកិច្ចសន្ទនា' : 'Hide chats')
    : (isKhmer.value ? 'បើកបញ្ជីកិច្ចសន្ទនា' : 'Show chats')
);

const themeLabel = computed(() =>
  isDarkMode.value
    ? (isKhmer.value ? 'ប្តូរទៅពន្លឺភ្លឺ' : 'Switch to light mode')
    : (isKhmer.value ? 'ប្តូរទៅពន្លឺងងឹត' : 'Switch to dark mode')
);
</script>
