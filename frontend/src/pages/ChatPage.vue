<template>
  <div class="flex flex-col h-screen h-[100dvh] bg-paper text-ink overflow-hidden font-sans">
    
    <!-- Top Header Navigation (Fixed top shell) -->
    <Header
      class="shrink-0"
      :sidebar-open="isSidebarOpen"
      :language="language"
      @toggle-sidebar="toggleSidebar"
      @toggle-language="toggleLanguage"
      @open-settings="isSettingsOpen = true"
      @new-chat="handleNewChat"
    />

    <!-- Main Container with Sidebar + Chat Area -->
    <div class="flex flex-1 min-h-0 overflow-hidden relative">
      
      <!-- Collapsible ChatGPT-style Sidebar -->
      <Sidebar
        :is-open="isSidebarOpen"
        :sessions="sessions"
        :current-session-id="currentSessionId"
        :language="language"
        :user-profile="userProfile"
        :is-mobile="isMobile"
        @toggle="toggleSidebar"
        @close="isSidebarOpen = false"
        @select-session="handleSelectSession"
        @new-chat="handleNewChat"
        @delete-session="handleDeleteSession"
        @rename-session="handleRenameSession"
        @open-settings="isSettingsOpen = true"
        @select-category="handleCategorySelect"
      />

      <!-- Conversation Viewport (Beside sidebar on desktop, full-width on mobile) -->
      <main class="flex-1 flex flex-col h-full min-w-0 bg-paper overflow-hidden relative">
        
        <!-- Welcome screen (empty conversation) -->
        <div
          v-if="messages.length === 0"
          class="flex-1 overflow-y-auto px-5 sm:px-10 py-10 flex flex-col min-h-0"
        >
          <div class="w-full max-w-2xl mx-auto my-auto">
            <!-- The current language leads; the other follows, so you can see it speaks both -->
            <h1
              :lang="isKhmer ? 'km' : 'en'"
              :class="[
                'font-display text-accent tracking-wide',
                isKhmer ? 'text-[46px] sm:text-[64px] leading-[1.35]' : 'text-[54px] sm:text-[76px] leading-[0.95]'
              ]"
            >
              {{ isKhmer ? 'ថ្ងៃនេះទៅណា?' : 'Where to today?' }}
            </h1>
            <p
              :lang="isKhmer ? 'en' : 'km'"
              aria-hidden="true"
              :class="[
                'font-display text-muted tracking-wide',
                isKhmer ? 'text-[24px] sm:text-[28px] leading-none mt-1' : 'text-[22px] sm:text-[27px] leading-[1.5] mt-1'
              ]"
            >
              {{ isKhmer ? 'Where to today?' : 'ថ្ងៃនេះទៅណា?' }}
            </p>
            <p :class="['text-[15px] sm:text-base text-muted mt-4 max-w-xl', isKhmer ? 'leading-[1.85]' : 'leading-relaxed']">
              {{ isKhmer
                ? 'សួរអំពីប្រាសាទ កោះ ម្ហូបអាហារ ការធ្វើដំណើរ និងថវិកា នៅគ្រប់ទីកន្លែងក្នុងប្រទេសកម្ពុជា។ ខ្ញុំឆ្លើយជាភាសាខ្មែរ ឬអង់គ្លេស។'
                : 'Ask about temples, islands, food, getting around and budgets, anywhere in Cambodia. Answers in English or Khmer.' }}
            </p>

            <div class="mt-7">
              <ChatInput
                @send-message="handleSendMessage"
                @stop-generating="handleStopGenerating"
                :is-loading="isLoading"
                :language="language"
                :is-centered="true"
              />
            </div>

            <!-- Starter ideas, each with the province it's about -->
            <ul class="mt-8 border-t border-line" :aria-label="isKhmer ? 'គំនិតសម្រាប់ចាប់ផ្តើម' : 'Ideas to start with'">
              <li v-for="card in currentWelcomePrompts" :key="card.id" class="border-b border-line">
                <button
                  type="button"
                  @click="handleSendMessage(card.prompt)"
                  class="w-full flex items-center gap-3 py-3 px-1 text-left cursor-pointer group"
                >
                  <component :is="card.icon" :size="18" class="text-mekong shrink-0" aria-hidden="true" />
                  <span class="flex-1 min-w-0 text-[15px] text-ink group-hover:text-accent transition-colors truncate">
                    {{ card.title }}
                  </span>
                  <span class="hidden sm:block text-[13px] text-muted shrink-0">{{ card.place }}</span>
                </button>
              </li>
            </ul>
            <button
              type="button"
              @click="refreshWelcomePrompts"
              class="mt-3 -ml-1 inline-flex items-center gap-1.5 px-1 py-1 rounded-md text-[13px] font-medium text-muted hover:text-ink transition-colors cursor-pointer"
            >
              <Shuffle :size="14" :class="['transition-transform duration-300', isRefreshingWelcome ? 'rotate-180' : '']" aria-hidden="true" />
              <span>{{ isKhmer ? 'បង្ហាញគំនិតផ្សេងទៀត' : 'Show other ideas' }}</span>
            </button>
          </div>
        </div>

        <!-- Active Conversation State -->
        <template v-else>
          <ChatWindow
            :messages="messages"
            :is-loading="isLoading"
            :error="error"
            :language="language"
            @send-message="handleSendMessage"
            @regenerate="handleRegenerate"
            @edit-message="handleEditMessage"
          />
          <ChatInput
            @send-message="handleSendMessage"
            @stop-generating="handleStopGenerating"
            :is-loading="isLoading"
            :language="language"
            :is-centered="false"
          />
        </template>
      </main>
    </div>

    <!-- Settings Modal -->
    <SettingsModal
      :is-open="isSettingsOpen"
      :language="language"
      :user-profile="userProfile"
      @close="isSettingsOpen = false"
      @update:language="language = $event"
      @update:user-profile="userProfile = $event"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, markRaw } from 'vue';
import {
  Shuffle, Landmark, Utensils, Calendar, Coins, Sun, MapPin, Compass, Palmtree
} from 'lucide-vue-next';
import Header from '../components/layout/Header.vue';
import Sidebar from '../components/layout/Sidebar.vue';
import ChatWindow from '../components/chat/ChatWindow.vue';
import ChatInput from '../components/chat/ChatInput.vue';
import SettingsModal from '../components/modals/SettingsModal.vue';
import {
  sendMessage,
  streamMessage,
  fetchChatSuggestions,
  fetchChatSessions,
  fetchChatSession,
  renameChatSession,
  deleteChatSession,
  clearAllChatSessions,
  cleanTextEncoding,
} from '../services/chatService';

const language = ref('en');
const sessions = ref([]);
const currentSessionId = ref(null);
const messages = ref([]);
const isLoading = ref(false);
const error = ref(null);
const isSettingsOpen = ref(false);
const isSidebarOpen = ref(true);
const isMobile = ref(false);
const streamAbortController = ref(null);

const isKhmer = computed(() => language.value === 'km');

const checkMobileScreen = () => {
  const mobile = window.innerWidth < 768;
  if (mobile !== isMobile.value) {
    isMobile.value = mobile;
    if (mobile) {
      isSidebarOpen.value = false;
    } else {
      isSidebarOpen.value = true;
    }
  }
};

const toggleSidebar = () => {
  isSidebarOpen.value = !isSidebarOpen.value;
};

const toggleLanguage = () => {
  language.value = language.value === 'en' ? 'km' : 'en';
};

const handleCategorySelect = (prompt) => {
  if (isMobile.value) {
    isSidebarOpen.value = false;
  }
  handleSendMessage(prompt);
};

const enWelcomePromptsPool = [
  { id: 'itinerary', place: 'Siem Reap', icon: markRaw(Calendar), title: 'Plan a 3-day trip to Siem Reap', prompt: 'Plan a 3-day trip to Siem Reap with travel recommendations, cultural sites, and estimated budget.' },
  { id: 'angkor', place: 'Siem Reap', icon: markRaw(Landmark), title: 'Explore Angkor Wat & sunrise spots', prompt: 'What is the history, best sunrise spot, and ticket options for visiting Angkor Wat?' },
  { id: 'phnom_penh', place: 'Phnom Penh', icon: markRaw(Landmark), title: 'Discover Phnom Penh highlights', prompt: 'What are the top attractions, Royal Palace hours, and riverfront sights in Phnom Penh?' },
  { id: 'islands', place: 'Preah Sihanouk', icon: markRaw(Palmtree), title: 'Koh Rong & island paradise getaways', prompt: 'How do I travel to Koh Rong, and what are the best beaches and speed ferries?' },
  { id: 'food', place: 'All of Cambodia', icon: markRaw(Utensils), title: 'Authentic Khmer dishes & street food', prompt: 'What authentic Khmer dishes like Fish Amok, Lok Lak, and pepper crab are must-try?' },
  { id: 'kampot', place: 'Kep & Kampot', icon: markRaw(MapPin), title: 'Kep crab market & Bokor Mountain', prompt: 'Tell me about fresh Kampot pepper crab in Kep and visiting Bokor National Park.' },
  { id: 'battambang', place: 'Battambang', icon: markRaw(Compass), title: 'Battambang Bamboo Train & bat caves', prompt: 'Tell me about the Bamboo Train, French colonial heritage, and bat caves in Battambang.' },
  { id: 'budget', place: 'All of Cambodia', icon: markRaw(Coins), title: 'Cambodia travel budget & currency tips', prompt: 'What should I know about travel costs, currency exchange (USD vs Riel), and tipping in Cambodia?' },
  { id: 'mondulkiri', place: 'Mondulkiri', icon: markRaw(MapPin), title: 'Mondulkiri waterfalls & eco-tourism', prompt: 'What are the top waterfalls, elephant sanctuaries, and eco-tourism spots in Mondulkiri?' },
  { id: 'weather', place: 'All of Cambodia', icon: markRaw(Sun), title: 'Best time to visit Cambodia & seasons', prompt: 'What is the best time of year to visit Cambodia in terms of weather, seasons, and festivals?' }
];

const kmWelcomePromptsPool = [
  { id: 'itinerary', place: 'សៀមរាប', icon: markRaw(Calendar), title: 'រៀបចំគម្រោងដើរលេង ៣ ថ្ងៃនៅសៀមរាប', prompt: 'រៀបចំគម្រោងដើរលេង ៣ ថ្ងៃនៅសៀមរាប រួមទាំងប្រាសាទបុរាណ ការស្នាក់នៅ និងការប៉ាន់ស្មានថវិកា។' },
  { id: 'angkor', place: 'សៀមរាប', icon: markRaw(Landmark), title: 'ទស្សនាប្រាសាទអង្គរវត្ត និងមើលថ្ងៃរះ', prompt: 'តើប្រវត្តិសាស្ត្រអង្គរវត្ត កន្លែងមើលថ្ងៃរះ និងតម្លៃសំបុត្រទស្សនាមានអ្វីខ្លះ?' },
  { id: 'phnom_penh', place: 'ភ្នំពេញ', icon: markRaw(Landmark), title: 'ដើរលេងរាជធានីភ្នំពេញ និងព្រះបរមរាជវាំង', prompt: 'តើនៅភ្នំពេញមានកន្លែងកម្សាន្ត ព្រះបរមរាជវាំង និងមាត់ទន្លេណាខ្លះគួរទៅដើរលេង?' },
  { id: 'islands', place: 'ព្រះសីហនុ', icon: markRaw(Palmtree), title: 'ដំណើរកម្សាន្តកោះរ៉ុង និងឆ្នេរសមុទ្រ', prompt: 'តើត្រូវធ្វើដំណើរទៅកោះរ៉ុងយ៉ាងដូចម្តេច និងមានឆ្នេរខ្សាច់ណាស្អាតខ្លះ?' },
  { id: 'food', place: 'ទូទាំងប្រទេស', icon: markRaw(Utensils), title: 'ម្ហូបខ្មែរប្រពៃណី និងអាមុកត្រីឆ្ងាញ់ៗ', prompt: 'តើម្ហូបខ្មែរប្រពៃណីណាខ្លះដូចជាអាមុក ឡុកឡាក់ និងក្តាមឆាម្រេចដែលត្រូវតែភ្លក្ស?' },
  { id: 'kampot', place: 'កែប និងកំពត', icon: markRaw(MapPin), title: 'ក្តាមឆាម្រេចខ្ចីនៅកែប និងភ្នំបូកគោ', prompt: 'សូមប្រាប់អំពីក្តាមឆាម្រេចខ្ចីនៅកែប និងការដើរលេងឧទ្យានជាតិភ្នំបូកគោ ខេត្តកំពត។' },
  { id: 'battambang', place: 'បាត់ដំបង', icon: markRaw(Compass), title: 'ជិះឡូរី និងមើលហ្វូងប្រចៀវបាត់ដំបង', prompt: 'សូមណែនាំដំណើរកម្សាន្តជិះឡូរីបាត់ដំបង និងទស្សនាហ្វូងប្រចៀវរាប់លាននៅភ្នំសំពៅ។' },
  { id: 'budget', place: 'ទូទាំងប្រទេស', icon: markRaw(Coins), title: 'ការប៉ាន់ស្មានថវិកា និងការចាយប្រាក់រៀល', prompt: 'តើការចាយវាយថវិកាដើរលេង និងការចាយប្រាក់រៀលធៀបដុល្លារនៅកម្ពុជាត្រូវដឹងអ្វីខ្លះ?' },
  { id: 'mondulkiri', place: 'មណ្ឌលគិរី', icon: markRaw(MapPin), title: 'ទឹកធ្លាក់ប៊ូស្រា និងទេសចរណ៍មណ្ឌលគិរី', prompt: 'តើដំណើរកម្សាន្តទៅមណ្ឌលគិរី ទឹកធ្លាក់ប៊ូស្រា និងជម្រកដំរីមានអ្វីគួរចាប់អារម្មណ៍?' },
  { id: 'weather', place: 'ទូទាំងប្រទេស', icon: markRaw(Sun), title: 'រដូវកាលល្អបំផុតសម្រាប់ដើរលេងនៅកម្ពុជា', prompt: 'តើរដូវកាលណាដែលល្អបំផុតសម្រាប់ធ្វើដំណើរកម្សាន្តនៅប្រទេសកម្ពុជា?' }
];

const currentWelcomePrompts = ref([]);
const isRefreshingWelcome = ref(false);

const getFreshWelcomePrompts = (excludeIds = []) => {
  const pool = isKhmer.value ? kmWelcomePromptsPool : enWelcomePromptsPool;
  const available = pool.filter(p => !excludeIds.includes(p.id));
  const candidatePool = available.length >= 4 ? available : pool;
  const shuffled = [...candidatePool].sort(() => 0.5 - Math.random());
  return shuffled.slice(0, 4);
};

const refreshWelcomePrompts = () => {
  isRefreshingWelcome.value = true;
  const currentIds = currentWelcomePrompts.value.map(p => p.id);
  currentWelcomePrompts.value = getFreshWelcomePrompts(currentIds);
  setTimeout(() => {
    isRefreshingWelcome.value = false;
  }, 400);
};

watch(
  () => language.value,
  () => {
    currentWelcomePrompts.value = getFreshWelcomePrompts();
  },
  { immediate: true }
);

// User Profile state with localStorage persistence
const getInitialProfile = () => {
  try {
    const stored = localStorage.getItem('cambodia_ai_user_profile');
    return stored ? JSON.parse(stored) : { name: 'Traveler', email: '', travelStyle: 'cultural', preferredDestinations: ['siem_reap'] };
  } catch (e) {
    return { name: 'Traveler', email: '', travelStyle: 'cultural', preferredDestinations: ['siem_reap'] };
  }
};

const userProfile = ref(getInitialProfile());

watch(userProfile, (newVal) => {
  try {
    localStorage.setItem('cambodia_ai_user_profile', JSON.stringify(newVal));
  } catch (e) {}
}, { deep: true });

watch(language, (newLang) => {
  try {
    document.documentElement.lang = newLang;
    document.documentElement.setAttribute('data-lang', newLang);
  } catch (e) {}
}, { immediate: true });

const mapServerMessages = (list) =>
  list.map((m, idx) => ({
    id: m.id || (idx + 1),
    sender: m.sender || (m.role === 'assistant' ? 'ai' : m.role || 'user'),
    message: m.message || m.content || '',
    created_at: m.created_at || new Date().toISOString(),
  }));

const loadSessions = async () => {
  try {
    const data = await fetchChatSessions();
    sessions.value = data || [];
  } catch (err) {
    console.warn('Could not load chat sessions:', err);
  }
  return sessions.value;
};

const handleSelectSession = async (sessionId) => {
  if (!sessionId) return;
  currentSessionId.value = sessionId;
  localStorage.setItem('aichat_last_active_session_id', sessionId);
  error.value = null;

  try {
    const data = await fetchChatSession(sessionId);
    const resData = (data && data.data) ? data.data : data;
    if (resData && Array.isArray(resData.messages)) {
      messages.value = mapServerMessages(resData.messages);
      if (resData.metadata && resData.metadata.language) {
        language.value = resData.metadata.language;
      }
    }
  } catch (err) {
    console.warn('Could not load chat session:', err);
  }
};

const handleNewChat = () => {
  if (streamAbortController.value) {
    streamAbortController.value.abort();
    streamAbortController.value = null;
  }
  currentSessionId.value = null;
  localStorage.removeItem('aichat_last_active_session_id');
  messages.value = [];
  error.value = null;
  isLoading.value = false;
};

const handleClearChat = async () => {
  sessions.value = [];
  handleNewChat();
  try {
    await clearAllChatSessions();
  } catch (err) {
    console.warn('Error clearing sessions on server:', err);
  }
};

const handleDeleteSession = async (sessionId) => {
  if (!sessionId) return;
  sessions.value = sessions.value.filter((s) => s.session_id !== sessionId);
  if (currentSessionId.value === sessionId) {
    handleNewChat();
  }
  try {
    await deleteChatSession(sessionId);
  } catch (err) {
    console.warn('Error deleting session on server:', err);
  }
};

const handleRenameSession = async ({ sessionId, newTitle }) => {
  if (!sessionId || !newTitle) return;
  const target = sessions.value.find((s) => s.session_id === sessionId);
  if (target) {
    target.title = newTitle;
  }
  try {
    await renameChatSession(sessionId, newTitle);
  } catch (err) {
    console.warn('Error renaming session on server:', err);
  }
};

const handleStopGenerating = () => {
  if (streamAbortController.value) {
    streamAbortController.value.abort();
    streamAbortController.value = null;
  }
  isLoading.value = false;
};

const handleSendMessage = async (text, attachments = [], isRegenerate = false) => {
  if (!text || !text.trim() || isLoading.value) return;

  error.value = null;
  const userMessageText = text.trim();

  // Optimistically append user message to UI if not regenerating
  if (!isRegenerate) {
    const tempUserMsg = {
      id: Date.now(),
      sender: 'user',
      message: userMessageText,
      attachments: attachments,
      created_at: new Date().toISOString(),
    };
    messages.value = [...messages.value, tempUserMsg];
  }
  isLoading.value = true;

  let activeSid = currentSessionId.value || `session_${Date.now()}`;
  currentSessionId.value = activeSid;
  localStorage.setItem('aichat_last_active_session_id', activeSid);

  const historyPayload = messages.value
    .filter((m) => m && (m.message || m.content))
    .map((m) => ({
      role: m.sender === 'user' || m.role === 'user' ? 'user' : 'assistant',
      content: m.message || m.content || '',
    }))
    .slice(-10);

  // Setup AI message placeholder in chat window
  const aiMsgId = Date.now() + 1;
  const aiMsg = {
    id: aiMsgId,
    sender: 'ai',
    message: '',
    userQuery: userMessageText,
    sources: [],
    suggestions: [],
    topic: '',
    created_at: new Date().toISOString(),
  };
  messages.value = [...messages.value, aiMsg];

  let streamSucceeded = false;

  // 1. Real-time SSE streaming
  streamAbortController.value = new AbortController();
  let accumulated = '';

  try {
    await streamMessage(
      {
        message: userMessageText,
        language: language.value,
        session_id: activeSid,
        history: historyPayload,
        attachments: attachments,
      },
      {
        signal: streamAbortController.value.signal,
        onChunk: (token) => {
          accumulated += token;
          const target = messages.value.find((m) => m.id === aiMsgId);
          if (target) {
            target.message = cleanTextEncoding(accumulated);
          }
        },
        onSuggestions: (suggestions, topic) => {
          const target = messages.value.find((m) => m.id === aiMsgId);
          if (target && suggestions) {
            target.suggestions = suggestions;
            if (topic) target.topic = topic;
          }
        },
        onDone: () => {
          streamSucceeded = true;
        },
        onError: (err) => {
          console.warn('Streaming encountered an issue, will fallback to non-streaming API:', err);
        },
      }
    );
  } catch (streamErr) {
    console.warn('Streaming exception:', streamErr);
  } finally {
    streamAbortController.value = null;
  }

  // 2. If streaming completed successfully and provided content
  const currentAiMsg = messages.value.find((m) => m.id === aiMsgId);
  if (streamSucceeded && currentAiMsg && currentAiMsg.message.trim().length > 0) {
    isLoading.value = false;

    // Auto-fetch context-aware follow-up suggestions if stream didn't yield them
    if (!currentAiMsg.suggestions || currentAiMsg.suggestions.length === 0) {
      fetchChatSuggestions({
        message: userMessageText,
        answer: currentAiMsg.message,
        session_id: activeSid,
        language: language.value,
        history: historyPayload,
      }).then((suggRes) => {
        if (suggRes && suggRes.suggestions && suggRes.suggestions.length > 0) {
          currentAiMsg.suggestions = suggRes.suggestions;
          if (suggRes.topic) currentAiMsg.topic = suggRes.topic;
        }
      }).catch(() => {});
    }

    loadSessions();
    return;
  }

  // 3. Fallback: standard API call if streaming failed or produced no tokens
  try {
    const response = await sendMessage({
      message: userMessageText,
      language: language.value,
      session_id: activeSid,
      history: historyPayload,
      attachments: attachments,
    });

    const resData = response?.data;
    const apiPayload = (resData && typeof resData === 'object') ? resData : response;
    const answerText =
      apiPayload?.answer ||
      apiPayload?.message_text ||
      (apiPayload?.message && apiPayload.message !== 'Message processed successfully.' ? apiPayload.message : '') ||
      '';

    if (answerText) {
      if (currentAiMsg) {
        currentAiMsg.message = cleanTextEncoding(answerText);
        currentAiMsg.model = apiPayload?.model;
        currentAiMsg.sources = apiPayload?.sources || [];
        currentAiMsg.suggestions = apiPayload?.suggestions || [];
        if (apiPayload?.topic) currentAiMsg.topic = apiPayload.topic;
        currentAiMsg.weather = apiPayload?.weather;
        currentAiMsg.currency = apiPayload?.currency;
        currentAiMsg.itinerary = apiPayload?.itinerary;
        currentAiMsg.recommendations = apiPayload?.recommendations;
      }
      loadSessions();
      return;
    }
  } catch (apiErr) {
    console.warn('Chat API call failed:', apiErr);
  } finally {
    isLoading.value = false;
  }

  // The AI service could not be reached
  const isKm = language.value === 'km' || /[\u1780-\u17FF]/.test(userMessageText || '');
  if (currentAiMsg) {
    currentAiMsg.message = isKm
      ? 'មិនអាចភ្ជាប់ទៅកាន់សេវា AngkorVers AI បានទេ។ សូមព្យាយាមម្តងទៀត។'
      : 'Unable to reach the AngkorVers AI service. Please try again.';
    currentAiMsg.sources = [];
    currentAiMsg.suggestions = [];
  }
};

const handleRegenerate = async () => {
  if (messages.value.length === 0 || isLoading.value) return;
  if (messages.value[messages.value.length - 1]?.sender === 'ai') {
    messages.value = messages.value.slice(0, -1);
  }
  const lastUserMsg = [...messages.value].reverse().find((m) => m.sender === 'user' || m.role === 'user');
  if (lastUserMsg && lastUserMsg.message) {
    handleSendMessage(lastUserMsg.message, lastUserMsg.attachments || [], true);
  }
};

const handleEditMessage = async ({ id, newText, index, message: origMsg }) => {
  if (!newText || !newText.trim() || isLoading.value) return;

  let targetIndex = index;
  if (targetIndex === undefined || targetIndex < 0) {
    targetIndex = messages.value.findIndex((m) => m.id === id);
  }
  if (targetIndex === -1) return;

  const attachments = origMsg?.attachments || messages.value[targetIndex]?.attachments || [];
  messages.value = messages.value.slice(0, targetIndex);
  await handleSendMessage(newText.trim(), attachments, false);
};

onMounted(() => {
  const mobile = window.innerWidth < 768;
  isMobile.value = mobile;
  isSidebarOpen.value = !mobile;
  window.addEventListener('resize', checkMobileScreen);

  // Remove the chat copy older versions kept in the browser
  localStorage.removeItem('aichat_local_sessions');
  const lastSessionId = localStorage.getItem('aichat_last_active_session_id');
  if (lastSessionId) {
    handleSelectSession(lastSessionId);
  }

  loadSessions();
});

onUnmounted(() => {
  window.removeEventListener('resize', checkMobileScreen);
  if (streamAbortController.value) {
    streamAbortController.value.abort();
  }
});
</script>
