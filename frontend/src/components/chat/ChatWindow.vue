<template>
  <div ref="chatContainerRef" class="flex-1 overflow-y-auto px-4 pt-6 pb-2 sm:px-6 sm:pt-10 bg-paper">
    <div class="max-w-3xl mx-auto space-y-8">
      
      <!-- Active Chat Conversation Messages -->
      <ChatMessage
        v-for="(msg, index) in messages"
        :key="msg.id || index"
        :message="msg"
        :language="language"
        :is-latest="index === messages.length - 1 && !isLoading"
        @regenerate="$emit('regenerate')"
        @select-suggestion="(s) => $emit('send-message', s)"
        @edit-message="(payload) => $emit('edit-message', { ...payload, index })"
      />

      <!-- Loading / Typing Indicator: visible while waiting for tokens -->
      <TypingIndicator v-if="showTypingIndicator" :language="language" />

      <!-- Error Alert Box -->
      <div
        v-if="error"
        role="alert"
        class="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900/60 text-rose-800 dark:text-rose-200 text-sm flex items-start gap-3"
      >
        <AlertCircle :size="20" class="text-rose-500 shrink-0 mt-0.5" />
        <div class="flex-1 min-w-0">
          <p class="font-semibold text-rose-900 dark:text-rose-100">{{ isKhmer ? 'មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ' : "Couldn't reach the server" }}</p>
          <p class="text-xs text-rose-700 dark:text-rose-300 mt-1 break-words leading-relaxed">{{ error }}</p>
        </div>
      </div>

      <div ref="messagesEndRef"></div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted } from 'vue';
import { AlertCircle } from 'lucide-vue-next';
import ChatMessage from './ChatMessage.vue';
import TypingIndicator from './TypingIndicator.vue';

const props = defineProps({
  messages: {
    type: Array,
    default: () => [],
  },
  isLoading: {
    type: Boolean,
    default: false,
  },
  error: {
    type: String,
    default: null,
  },
  language: {
    type: String,
    default: 'en',
  },
});

defineEmits(['send-message', 'regenerate', 'edit-message']);

const messagesEndRef = ref(null);
const chatContainerRef = ref(null);
const isKhmer = computed(() => props.language === 'km');

const showTypingIndicator = computed(() => {
  if (!props.isLoading) return false;
  if (!props.messages || props.messages.length === 0) return true;
  const lastMsg = props.messages[props.messages.length - 1];
  return (
    lastMsg.sender === 'user' ||
    lastMsg.role === 'user' ||
    !lastMsg.message ||
    !String(lastMsg.message).trim()
  );
});

const scrollToBottom = () => {
  nextTick(() => {
    messagesEndRef.value?.scrollIntoView({ behavior: 'smooth' });
  });
};

watch(
  () => [props.messages.length, props.isLoading],
  () => {
    scrollToBottom();
  }
);

onMounted(() => {
  scrollToBottom();
});
</script>
