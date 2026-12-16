<template>
  <div :class="['w-full', isCentered ? '' : 'bg-gradient-to-t from-paper from-70% to-transparent pt-3 pb-3 px-3 sm:px-6 sticky bottom-0 z-20']">
    <form @submit.prevent="handleSubmit" :class="isCentered ? '' : 'max-w-3xl mx-auto'">

      <div class="bg-surface border border-line hover:border-zinc-300 dark:hover:border-zinc-600 focus-within:border-accent focus-within:ring-4 focus-within:ring-accent/10 rounded-2xl px-2 py-2 transition-colors shadow-lift">

        <!-- Attached files -->
        <div v-if="attachments.length > 0" class="flex flex-wrap gap-1.5 px-1.5 pb-2">
          <div
            v-for="(att, idx) in attachments"
            :key="idx"
            class="flex items-center gap-1.5 bg-sunken border border-line pl-2.5 pr-1 py-1 rounded-lg text-[13px] text-ink"
          >
            <ImageIcon :size="14" class="text-muted" aria-hidden="true" />
            <span class="truncate max-w-[140px]">{{ att.name }}</span>
            <button
              type="button"
              @click="removeAttachment(idx)"
              class="p-0.5 rounded text-muted hover:text-rose-600 transition-colors cursor-pointer"
              :aria-label="(isKhmer ? 'ដកចេញ ' : 'Remove ') + att.name"
            >
              <X :size="13" />
            </button>
          </div>
        </div>

        <div class="flex items-end gap-1.5">
          <input
            type="file"
            ref="fileInputRef"
            @change="handleFileChange"
            multiple
            accept="image/*,.pdf,.doc,.docx,.txt,.md"
            class="hidden"
          />

          <button
            type="button"
            @click="fileInputRef?.click()"
            :disabled="isLoading"
            class="w-9 h-9 rounded-xl flex items-center justify-center text-muted hover:text-ink hover:bg-sunken transition-colors shrink-0 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
            :aria-label="isKhmer ? 'ភ្ជាប់រូបភាព ឬឯកសារ' : 'Attach a photo or file'"
            :title="isKhmer ? 'ភ្ជាប់រូបភាព ឬឯកសារ' : 'Attach a photo or file'"
          >
            <Paperclip :size="18" />
          </button>

          <textarea
            ref="textareaRef"
            rows="1"
            v-model="text"
            @input="adjustHeight"
            @keydown="handleKeyDown"
            :placeholder="placeholder"
            :aria-label="isKhmer ? 'សាររបស់អ្នក' : 'Your message'"
            :disabled="isLoading"
            :class="[
              'flex-1 bg-transparent text-[15px] text-ink placeholder-muted/80 focus:outline-none resize-none px-1 py-[7px] max-h-40 min-h-[36px]',
              isKhmer || /[\u1780-\u17FF]/.test(text) ? 'leading-[1.75]' : 'leading-relaxed'
            ]"
          ></textarea>

          <button
            v-if="isLoading"
            type="button"
            @click="$emit('stop-generating')"
            class="w-9 h-9 rounded-xl bg-ink text-paper hover:opacity-85 flex items-center justify-center shrink-0 transition-opacity cursor-pointer"
            :title="isKhmer ? 'បញ្ឈប់' : 'Stop'"
            aria-label="Stop generating"
          >
            <Square :size="12" class="fill-current" />
          </button>

          <button
            v-else
            type="submit"
            :disabled="!hasContent"
            class="w-9 h-9 rounded-xl bg-accent text-accent-on hover:bg-accent-hover flex items-center justify-center shrink-0 transition-colors cursor-pointer disabled:bg-sunken disabled:text-muted disabled:cursor-not-allowed"
            :aria-label="isKhmer ? 'ផ្ញើ' : 'Send message'"
          >
            <ArrowUp :size="18" :stroke-width="2.25" />
          </button>
        </div>
      </div>

      <p v-if="!isCentered" class="text-[12px] text-center text-muted mt-2 select-none">
        {{ isKhmer ? 'AngkorVers AI អាចមានកំហុស។ សូមផ្ទៀងផ្ទាត់ម៉ោង និងតម្លៃមុនពេលធ្វើដំណើរ។' : 'AngkorVers AI can make mistakes. Check opening hours and prices before you go.' }}
      </p>
    </form>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, watch } from 'vue';
import { Paperclip, ArrowUp, Square, X, Image as ImageIcon } from 'lucide-vue-next';

const props = defineProps({
  isLoading: {
    type: Boolean,
    default: false,
  },
  language: {
    type: String,
    default: 'en',
  },
  isCentered: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(['send-message', 'stop-generating']);

const text = ref('');
const attachments = ref([]);
const textareaRef = ref(null);
const fileInputRef = ref(null);

const isKhmer = computed(() => props.language === 'km');
const placeholder = computed(() =>
  isKhmer.value ? 'សួរអ្វីក៏បានអំពីកម្ពុជា' : 'Ask anything about Cambodia'
);
const hasContent = computed(() => text.value.trim().length > 0 || attachments.value.length > 0);

const adjustHeight = () => {
  nextTick(() => {
    if (textareaRef.value) {
      textareaRef.value.style.height = 'auto';
      const newHeight = Math.min(textareaRef.value.scrollHeight, 160);
      textareaRef.value.style.height = `${newHeight}px`;
    }
  });
};

const handleKeyDown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    handleSubmit();
  }
};

const handleFileChange = (e) => {
  const files = e.target.files;
  if (!files || files.length === 0) return;

  for (let i = 0; i < files.length; i++) {
    const file = files[i];
    const reader = new FileReader();
    reader.onload = (loadEvent) => {
      attachments.value.push({
        name: file.name,
        type: file.type,
        size: file.size,
        base64: loadEvent.target.result,
        data: loadEvent.target.result,
      });
    };
    reader.readAsDataURL(file);
  }
  if (fileInputRef.value) {
    fileInputRef.value.value = '';
  }
};

const removeAttachment = (idx) => {
  attachments.value.splice(idx, 1);
};

const handleSubmit = () => {
  if ((!text.value.trim() && attachments.value.length === 0) || props.isLoading) return;
  const currentMsg = text.value.trim();
  const currentAttachments = [...attachments.value];
  
  emit('send-message', currentMsg, currentAttachments);
  
  text.value = '';
  attachments.value = [];
  nextTick(() => {
    if (textareaRef.value) {
      textareaRef.value.style.height = 'auto';
    }
  });
};

watch(() => props.isLoading, (loading) => {
  if (!loading) {
    nextTick(() => {
      textareaRef.value?.focus();
    });
  }
});
</script>
