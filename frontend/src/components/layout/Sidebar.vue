<template>
  <aside
    :class="[
      'flex flex-col h-full bg-sunken border-line select-none shrink-0 transition-all duration-300 ease-in-out',
      // Mobile: drawer over the chat, below the 56px header
      'fixed top-14 bottom-0 left-0 z-40 w-[280px] max-w-[85vw] border-r shadow-lift',
      isOpen ? 'translate-x-0' : '-translate-x-full pointer-events-none',
      // Desktop: in-flow column beside the chat
      'md:relative md:top-0 md:bottom-auto md:left-auto md:z-10 md:max-w-none md:shadow-none md:pointer-events-auto md:translate-x-0',
      isOpen ? 'md:w-[280px] md:border-r' : 'md:w-0 md:border-r-0 md:overflow-hidden'
    ]"
    :aria-hidden="!isOpen"
  >
    <!-- Mobile backdrop -->
    <Teleport to="body">
      <Transition
        enter-active-class="transition-opacity duration-200 ease-out"
        enter-from-class="opacity-0"
        enter-to-class="opacity-100"
        leave-active-class="transition-opacity duration-200 ease-in"
        leave-from-class="opacity-100"
        leave-to-class="opacity-0"
      >
        <div
          v-if="isOpen && isMobile"
          @click="$emit('close')"
          class="fixed inset-x-0 top-14 bottom-0 z-30 bg-zinc-950/40 backdrop-blur-xs md:hidden cursor-pointer"
          aria-hidden="true"
        />
      </Transition>
    </Teleport>

    <!-- Fixed-width inner column, so text doesn't squash while the sidebar collapses -->
    <div class="w-[280px] h-full flex flex-col min-h-0 overflow-hidden">

      <!-- New chat and search -->
      <div class="p-3 space-y-2 shrink-0">
        <button
          type="button"
          @click="handleNewChat"
          class="w-full flex items-center gap-2 px-3 h-10 rounded-xl bg-accent text-accent-on hover:bg-accent-hover text-[14px] font-semibold transition-colors cursor-pointer"
        >
          <Plus :size="17" />
          <span>{{ isKhmer ? 'កិច្ចសន្ទនាថ្មី' : 'New chat' }}</span>
        </button>

        <div class="relative flex items-center">
          <Search :size="14" class="absolute left-3 text-muted pointer-events-none" />
          <input
            type="search"
            v-model="searchQuery"
            :placeholder="isKhmer ? 'ស្វែងរកកិច្ចសន្ទនា' : 'Search chats'"
            :aria-label="isKhmer ? 'ស្វែងរកកិច្ចសន្ទនា' : 'Search chats'"
            class="w-full h-9 pl-9 pr-8 rounded-lg bg-surface border border-line focus:border-accent text-[13px] text-ink placeholder-muted focus:outline-none transition-colors [&::-webkit-search-cancel-button]:hidden"
          />
          <button
            v-if="searchQuery"
            @click="searchQuery = ''"
            type="button"
            class="absolute right-2 p-0.5 rounded text-muted hover:text-ink cursor-pointer"
            :aria-label="isKhmer ? 'សម្អាតការស្វែងរក' : 'Clear search'"
          >
            <X :size="13" />
          </button>
        </div>
      </div>

      <!-- Chat history -->
      <nav class="flex-1 overflow-y-auto px-2 pb-2 min-h-0" :aria-label="isKhmer ? 'កិច្ចសន្ទនា' : 'Chats'">
        <p v-if="sessions.length > 0" class="px-2.5 pt-1 pb-1.5 text-[12px] font-medium text-muted">
          {{ isKhmer ? 'កិច្ចសន្ទនាថ្មីៗ' : 'Recent' }}
        </p>

        <div v-if="filteredSessions.length === 0" class="px-3 py-8 text-center text-muted text-[13px] leading-relaxed">
          <template v-if="searchQuery">
            {{ isKhmer ? 'រកមិនឃើញកិច្ចសន្ទនាដែលត្រូវនឹង' : 'No chats match' }} “{{ searchQuery }}”
          </template>
          <template v-else>
            {{ isKhmer ? 'កិច្ចសន្ទនារបស់អ្នកនឹងបង្ហាញនៅទីនេះ។' : 'Your chats will show up here.' }}
          </template>
        </div>

        <ul v-else class="space-y-0.5">
          <li
            v-for="sess in filteredSessions"
            :key="sess.session_id"
            :class="[
              'group relative flex items-center w-full h-9 pl-3 pr-1.5 rounded-lg text-[13px] transition-colors cursor-pointer',
              currentSessionId === sess.session_id
                ? 'bg-surface text-ink font-semibold shadow-2xs'
                : 'text-muted hover:bg-surface/60 hover:text-ink'
            ]"
            @click="handleSelect(sess.session_id)"
          >
            <!-- Saffron mark on the chat you're in -->
            <span
              v-if="currentSessionId === sess.session_id"
              class="absolute left-0 top-2 bottom-2 w-[3px] rounded-full bg-saffron"
              aria-hidden="true"
            />

            <!-- Renaming -->
            <form
              v-if="editingSessionId === sess.session_id"
              @submit.prevent="saveRename(sess.session_id)"
              class="flex-1 flex items-center gap-0.5"
              @click.stop
            >
              <input
                ref="renameInputRef"
                type="text"
                v-model="editTitle"
                @keydown.esc="cancelRename"
                class="w-full h-7 px-2 rounded-md bg-surface border border-accent text-[13px] text-ink focus:outline-none"
                :aria-label="isKhmer ? 'ឈ្មោះកិច្ចសន្ទនា' : 'Chat name'"
              />
              <button type="submit" class="p-1 rounded text-mekong hover:bg-sunken" :aria-label="isKhmer ? 'រក្សាទុក' : 'Save name'">
                <Check :size="14" />
              </button>
              <button type="button" @click="cancelRename" class="p-1 rounded text-muted hover:bg-sunken" :aria-label="isKhmer ? 'បោះបង់' : 'Cancel'">
                <X :size="14" />
              </button>
            </form>

            <span v-else class="flex-1 truncate">
              {{ sess.title || (isKhmer ? 'កិច្ចសន្ទនាថ្មី' : 'New chat') }}
            </span>

            <!-- Rename and delete, on hover or keyboard focus -->
            <div
              v-if="editingSessionId !== sess.session_id"
              class="flex items-center opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity"
              @click.stop
            >
              <button
                type="button"
                @click="startRename(sess)"
                class="p-1.5 rounded-md text-muted hover:text-ink hover:bg-sunken transition-colors"
                :aria-label="isKhmer ? 'ប្តូរឈ្មោះ' : 'Rename'"
                :title="isKhmer ? 'ប្តូរឈ្មោះ' : 'Rename'"
              >
                <Pencil :size="13" />
              </button>
              <button
                type="button"
                @click="$emit('delete-session', sess.session_id)"
                class="p-1.5 rounded-md text-muted hover:text-rose-600 dark:hover:text-rose-400 hover:bg-sunken transition-colors"
                :aria-label="isKhmer ? 'លុប' : 'Delete'"
                :title="isKhmer ? 'លុប' : 'Delete'"
              >
                <Trash2 :size="13" />
              </button>
            </div>
          </li>
        </ul>
      </nav>

      <!-- Profile -->
      <div class="p-3 border-t border-line shrink-0">
        <button
          type="button"
          @click="$emit('open-settings')"
          class="w-full flex items-center gap-2.5 p-1.5 rounded-xl hover:bg-surface transition-colors cursor-pointer text-left"
        >
          <span class="w-8 h-8 rounded-full bg-accent text-accent-on flex items-center justify-center font-semibold text-[13px] shrink-0">
            {{ userInitials }}
          </span>
          <span class="min-w-0 flex-1">
            <span class="text-[13px] font-semibold text-ink block truncate">{{ displayName }}</span>
            <span class="text-[12px] text-muted block -mt-0.5 truncate">
              {{ isKhmer ? 'ប្រវត្តិរូប និងការកំណត់' : 'Profile and settings' }}
            </span>
          </span>
          <Settings :size="15" class="text-muted shrink-0" />
        </button>
      </div>

    </div>
  </aside>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue';
import {
  Plus, Search, MessageSquare, Pencil, Trash2, Check, X,
  Settings
} from 'lucide-vue-next';

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: true,
  },
  sessions: {
    type: Array,
    default: () => [],
  },
  currentSessionId: {
    type: String,
    default: null,
  },
  language: {
    type: String,
    default: 'en',
  },
  userProfile: {
    type: Object,
    default: () => ({ name: 'Traveler' }),
  },
  isMobile: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits([
  'toggle',
  'close',
  'select-session',
  'new-chat',
  'delete-session',
  'rename-session',
  'open-settings',
]);

const searchQuery = ref('');
const editingSessionId = ref(null);
const editTitle = ref('');
const renameInputRef = ref(null);

const isKhmer = computed(() => props.language === 'km');

const displayName = computed(() => {
  return props.userProfile?.name?.trim() || 'Traveler';
});

const userInitials = computed(() => {
  return displayName.value.charAt(0).toUpperCase();
});

const filteredSessions = computed(() => {
  if (!props.sessions) return [];
  if (!searchQuery.value.trim()) return props.sessions;
  const q = searchQuery.value.toLowerCase().trim();
  return props.sessions.filter(
    (s) => s.title && s.title.toLowerCase().includes(q)
  );
});

const handleSelect = (sessionId) => {
  emit('select-session', sessionId);
  if (props.isMobile) {
    emit('close');
  }
};

const handleNewChat = () => {
  emit('new-chat');
  if (props.isMobile) {
    emit('close');
  }
};

const startRename = (sess) => {
  editingSessionId.value = sess.session_id;
  editTitle.value = sess.title || '';
  nextTick(() => {
    // Inside v-for, Vue collects the ref into an array.
    const input = Array.isArray(renameInputRef.value) ? renameInputRef.value[0] : renameInputRef.value;
    input?.focus();
    input?.select();
  });
};

const saveRename = (sessionId) => {
  if (editTitle.value.trim()) {
    emit('rename-session', { sessionId, newTitle: editTitle.value.trim() });
  }
  editingSessionId.value = null;
  editTitle.value = '';
};

const cancelRename = () => {
  editingSessionId.value = null;
  editTitle.value = '';
};
</script>
