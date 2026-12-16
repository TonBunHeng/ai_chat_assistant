<template>
  <div :class="['flex w-full', isUser ? 'justify-end' : 'justify-start']">
    <div :class="['group relative min-w-0', isUser ? 'max-w-[88%] sm:max-w-[75%] flex flex-col items-end' : 'w-full flex flex-col items-start']">

      <!-- Byline on answers -->
      <div v-if="!isUser && hasBody" class="flex items-center gap-2 mb-2">
        <img src="/tourism_logo.png" alt="" class="w-6 h-6 object-contain bg-white rounded-md ring-1 ring-line" />
        <span class="text-[13px] font-semibold text-ink">AngkorVers AI</span>
      </div>

      <div
        v-if="isUser || hasBody"
        :lang="hasKhmer ? 'km' : undefined"
        :class="[
          'text-[15px] sm:text-[16px]',
          hasKhmer ? 'leading-[1.8]' : 'leading-relaxed',
          isUser
            ? 'px-4 py-2.5 rounded-2xl rounded-br-md bg-accent text-accent-on'
            : 'w-full text-ink'
        ]"
      >
        <!-- Files you attached -->
        <div v-if="isUser && message.attachments && message.attachments.length > 0" class="mb-2 flex flex-wrap gap-1.5">
          <div
            v-for="(att, i) in message.attachments"
            :key="i"
            class="flex items-center gap-1 bg-accent-on/15 px-2 py-0.5 rounded-md text-[13px]"
          >
            <ImageIcon :size="12" aria-hidden="true" />
            <span class="truncate max-w-[140px]">{{ att.name }}</span>
          </div>
        </div>

        <!-- Editing your message -->
        <div v-if="isUser && isEditing" class="w-full min-w-[240px] sm:min-w-[340px]">
          <textarea
            ref="editTextareaRef"
            v-model="editText"
            @input="adjustEditHeight"
            @keydown="handleEditKeyDown"
            rows="2"
            class="w-full bg-transparent text-accent-on placeholder-accent-on/60 focus:outline-none resize-none py-1"
            :placeholder="isKhmer ? 'កែសាររបស់អ្នក' : 'Edit your message'"
            :aria-label="isKhmer ? 'កែសាររបស់អ្នក' : 'Edit your message'"
          ></textarea>
          <div class="flex items-center justify-end gap-2 mt-2 pt-2 border-t border-accent-on/20">
            <button
              type="button"
              @click="cancelEdit"
              class="px-3 py-1 text-[13px] rounded-lg font-medium hover:bg-accent-on/15 transition-colors cursor-pointer"
            >
              {{ isKhmer ? 'បោះបង់' : 'Cancel' }}
            </button>
            <button
              type="button"
              @click="saveEdit"
              :disabled="!editText.trim()"
              class="px-3 py-1 text-[13px] rounded-lg font-semibold bg-accent-on text-accent hover:opacity-90 disabled:opacity-50 transition-opacity cursor-pointer"
            >
              {{ isKhmer ? 'ផ្ញើម្តងទៀត' : 'Send again' }}
            </button>
          </div>
        </div>

        <!-- Your message -->
        <div v-else-if="isUser" class="whitespace-pre-wrap break-words">{{ textContent }}</div>

        <!-- Answer -->
        <div v-else class="message-text">
          <MarkdownRenderer :content="textContent" :is-khmer="hasKhmer" />
        </div>

        <WeatherCard v-if="!isUser && message.weather" :weather="message.weather" :language="language" />
        <ItineraryCard v-if="!isUser && message.itinerary" :itinerary="message.itinerary" :language="language" />
        <RecommendationCard
          v-if="!isUser && !message.itinerary && message.recommendations && message.recommendations.length > 0"
          :recommendations="message.recommendations"
          :language="language"
        />
        <CurrencyCard v-if="!isUser && message.currency" :currency="message.currency" :language="language" />

        <!-- Places this answer was checked against -->
        <section
          v-if="!isUser && !hasSpecializedCard && message.sources && message.sources.length > 0"
          class="mt-5"
          :aria-label="isKhmer ? 'ប្រភព' : 'Sources'"
        >
          <p class="text-[13px] text-muted mb-2">
            {{ isKhmer ? 'ផ្ទៀងផ្ទាត់ជាមួយមូលដ្ឋានទិន្នន័យទេសចរណ៍' : 'Checked against the travel database' }}
          </p>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <div
              v-for="(src, idx) in message.sources.slice(0, 2)"
              :key="idx"
              class="bg-surface border border-line rounded-xl px-3 py-2.5 text-[13px]"
            >
              <div class="flex items-baseline justify-between gap-2">
                <h4 class="font-semibold text-ink truncate">
                  {{ src.name || src.title || (isKhmer ? 'គោលដៅកម្ពុជា' : 'Cambodia destination') }}
                </h4>
                <span v-if="src.category || src.type" class="text-[12px] text-muted shrink-0 capitalize">
                  {{ src.category || src.type }}
                </span>
              </div>
              <div v-if="src.location || src.province" class="flex items-center gap-1 text-[12px] text-muted mt-0.5">
                <MapPin :size="12" class="text-mekong shrink-0" aria-hidden="true" />
                <span class="truncate">{{ src.location || src.province }}</span>
              </div>
              <div
                v-if="src.google_maps_url || (src.website_links && src.website_links.length) || (src.picture_links && src.picture_links.length)"
                class="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px] font-medium"
              >
                <a
                  v-if="src.google_maps_url"
                  :href="src.google_maps_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex items-center gap-1 text-mekong hover:underline"
                >
                  {{ isKhmer ? 'ផែនទី' : 'Map' }}<ExternalLink :size="11" aria-hidden="true" />
                </a>
                <template v-if="src.website_links && src.website_links.length">
                  <a
                    v-for="(wlink, widx) in src.website_links.slice(0, 1)"
                    :key="'web-'+widx"
                    :href="wlink.url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="inline-flex items-center gap-1 text-mekong hover:underline"
                    :title="wlink.title"
                  >
                    {{ isKhmer ? 'គេហទំព័រ' : 'Website' }}<ExternalLink :size="11" aria-hidden="true" />
                  </a>
                </template>
                <template v-if="src.picture_links && src.picture_links.length">
                  <a
                    v-for="(plink, pidx) in src.picture_links.slice(0, 1)"
                    :key="'pic-'+pidx"
                    :href="plink.image_url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="inline-flex items-center gap-1 text-mekong hover:underline"
                    :title="plink.caption"
                  >
                    {{ isKhmer ? 'រូបភាព' : 'Photo' }}<ExternalLink :size="11" aria-hidden="true" />
                  </a>
                </template>
              </div>
            </div>
          </div>
        </section>

        <!-- Follow-up questions (latest answer only) -->
        <section
          v-if="!isUser && isLatest && currentSuggestions && currentSuggestions.length > 0"
          class="mt-6"
          :aria-label="isKhmer ? 'សំណួរបន្ទាប់' : 'Follow-up questions'"
        >
          <div class="flex items-center justify-between gap-3 mb-2">
            <p class="text-[13px] text-muted truncate">{{ displayTopicTitle }}</p>
            <button
              type="button"
              @click.stop="refreshSuggestions"
              :disabled="isRefreshingSuggestions"
              class="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted hover:text-ink px-1.5 py-0.5 rounded-md transition-colors cursor-pointer disabled:opacity-50 shrink-0"
            >
              <RotateCcw :size="13" :class="isRefreshingSuggestions ? 'animate-spin' : ''" aria-hidden="true" />
              <span>{{ isKhmer ? 'សំណួរផ្សេងទៀត' : 'Other questions' }}</span>
            </button>
          </div>

          <div :class="['flex flex-wrap gap-2 transition-opacity', isRefreshingSuggestions ? 'opacity-50 pointer-events-none' : '']">
            <button
              v-for="(card, cIdx) in currentSuggestions"
              :key="cIdx"
              type="button"
              @click="$emit('select-suggestion', card.prompt || card.title)"
              class="inline-flex items-center gap-2 max-w-full pl-2.5 pr-3.5 py-2 rounded-xl border border-line bg-surface text-[14px] leading-snug text-ink text-left hover:border-accent hover:text-accent transition-colors cursor-pointer"
            >
              <component :is="card.icon" :size="15" class="text-mekong shrink-0" aria-hidden="true" />
              <span class="min-w-0">{{ card.title }}</span>
            </button>
          </div>
        </section>
      </div>

      <!-- Actions on your message -->
      <div
        v-if="isUser && !isEditing"
        class="flex items-center justify-end gap-0.5 mt-1 text-muted opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity"
      >
        <button
          type="button"
          @click="handleCopy"
          class="flex items-center gap-1 p-1.5 rounded-md hover:text-ink hover:bg-sunken transition-colors cursor-pointer"
          :aria-label="isKhmer ? 'ចម្លង' : 'Copy'"
          :title="isKhmer ? 'ចម្លង' : 'Copy'"
        >
          <Check v-if="copied" :size="14" class="text-mekong" />
          <Copy v-else :size="14" />
          <span v-if="copied" class="text-[12px] font-medium text-mekong">{{ isKhmer ? 'បានចម្លង' : 'Copied' }}</span>
        </button>
        <button
          type="button"
          @click="startEdit"
          class="p-1.5 rounded-md hover:text-ink hover:bg-sunken transition-colors cursor-pointer"
          :aria-label="isKhmer ? 'កែសារ' : 'Edit message'"
          :title="isKhmer ? 'កែសារ' : 'Edit message'"
        >
          <Pencil :size="14" />
        </button>
      </div>

      <!-- Actions on an answer -->
      <div v-if="!isUser && Boolean(textContent && textContent.trim())" class="flex items-center gap-0.5 mt-3 -ml-1.5 text-muted">
        <button
          type="button"
          @click="handleCopy"
          class="flex items-center gap-1 p-1.5 rounded-md hover:text-ink hover:bg-sunken transition-colors cursor-pointer"
          :aria-label="isKhmer ? 'ចម្លងចម្លើយ' : 'Copy answer'"
          :title="isKhmer ? 'ចម្លងចម្លើយ' : 'Copy answer'"
        >
          <Check v-if="copied" :size="14" class="text-mekong" />
          <Copy v-else :size="14" />
          <span v-if="copied" class="text-[12px] font-medium text-mekong">{{ isKhmer ? 'បានចម្លង' : 'Copied' }}</span>
        </button>
        <button
          type="button"
          @click="$emit('regenerate')"
          class="p-1.5 rounded-md hover:text-ink hover:bg-sunken transition-colors cursor-pointer"
          :aria-label="isKhmer ? 'សួរម្តងទៀត' : 'Ask again'"
          :title="isKhmer ? 'សួរម្តងទៀត' : 'Ask again'"
        >
          <RotateCcw :size="14" />
        </button>
        <button
          type="button"
          @click="handleFeedback('like')"
          :aria-pressed="feedback === 'like'"
          :class="['p-1.5 rounded-md transition-colors cursor-pointer', feedback === 'like' ? 'text-accent bg-accent/10' : 'hover:text-ink hover:bg-sunken']"
          :aria-label="isKhmer ? 'ចម្លើយល្អ' : 'Good answer'"
          :title="isKhmer ? 'ចម្លើយល្អ' : 'Good answer'"
        >
          <ThumbsUp :size="14" />
        </button>
        <button
          type="button"
          @click="handleFeedback('dislike')"
          :aria-pressed="feedback === 'dislike'"
          :class="['p-1.5 rounded-md transition-colors cursor-pointer', feedback === 'dislike' ? 'text-rose-600 dark:text-rose-400 bg-rose-500/10' : 'hover:text-ink hover:bg-sunken']"
          :aria-label="isKhmer ? 'ចម្លើយមិនល្អ' : 'Bad answer'"
          :title="isKhmer ? 'ចម្លើយមិនល្អ' : 'Bad answer'"
        >
          <ThumbsDown :size="14" />
        </button>
      </div>

    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, watch, markRaw } from 'vue';
import {
  Copy, Check, Pencil, MapPin, ThumbsUp, ThumbsDown, RotateCcw,
  Image as ImageIcon, ExternalLink, Compass,
  Landmark, Utensils, Calendar, Palmtree, Coins, Sun,
  Code, Calculator, Languages, Briefcase, Building2, GraduationCap
} from 'lucide-vue-next';
import ItineraryCard from './ItineraryCard.vue';
import WeatherCard from './WeatherCard.vue';
import RecommendationCard from './RecommendationCard.vue';
import CurrencyCard from '../cards/CurrencyCard.vue';
import MarkdownRenderer from './MarkdownRenderer.vue';
import { fetchChatSuggestions } from '../../services/chatService';

const props = defineProps({
  message: {
    type: Object,
    required: true,
  },
  language: {
    type: String,
    default: 'en',
  },
  isLatest: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(['regenerate', 'select-suggestion', 'edit-message']);

const copied = ref(false);
const feedback = ref(null);
const isEditing = ref(false);
const editText = ref('');
const editTextareaRef = ref(null);

const isUser = computed(() => props.message.sender === 'user' || props.message.role === 'user');
const isKhmer = computed(() => props.language === 'km');
const textContent = computed(() => props.message.message || props.message.content || '');
const hasKhmer = computed(() => isKhmer.value || /[\u1780-\u17FF]/.test(textContent.value));

const hasSpecializedCard = computed(() => {
  return Boolean(
    props.message.itinerary ||
    (props.message.recommendations && props.message.recommendations.length > 0) ||
    props.message.currency
  );
});

// Something to show: text, or one of the special cards.
const hasBody = computed(() => Boolean(textContent.value && textContent.value.trim()) || hasSpecializedCard.value);

const enTopicsPool = [
  { id: 'angkor_wat', icon: markRaw(Landmark), title: 'Explore Angkor Wat & ancient temples', prompt: 'Tell me about the history, architecture, and sunrise spots at Angkor Wat.' },
  { id: 'itinerary', icon: markRaw(Calendar), title: '3-Day Siem Reap cultural itinerary', prompt: 'Create a 3-day Siem Reap cultural itinerary with top temples, costs, and tips.' },
  { id: 'phnom_penh', icon: markRaw(Landmark), title: 'Phnom Penh Royal Palace & riverfront', prompt: 'What are the top attractions and riverside experiences to explore in Phnom Penh?' },
  { id: 'islands', icon: markRaw(Palmtree), title: 'Koh Rong & tropical white-sand beaches', prompt: 'Tell me about speed ferries, resorts, and beaches on Koh Rong and Koh Rong Sanloem.' },
  { id: 'crab', icon: markRaw(Utensils), title: 'Fresh Kampot pepper crab in Kep', prompt: 'Tell me about fresh Kampot pepper crab in Kep and visiting Kep Crab Market.' },
  { id: 'nature', icon: markRaw(MapPin), title: 'Bokor National Park in Kampot', prompt: 'What can I explore at Bokor National Park and the historic hill station in Kampot?' },
  { id: 'battambang', icon: markRaw(Compass), title: 'Battambang Bamboo Train & bat caves', prompt: 'Tell me about the Bamboo Train, colonial architecture, and bat caves in Battambang.' },
  { id: 'mondulkiri', icon: markRaw(MapPin), title: 'Mondulkiri waterfalls & eco-tourism', prompt: 'What are the top eco-tourism spots, elephant sanctuaries, and waterfalls in Mondulkiri?' },
  { id: 'food', icon: markRaw(Utensils), title: 'Must-try authentic Khmer dishes & Amok', prompt: 'What authentic Khmer dishes like Fish Amok, Lok Lak, and Nom Banh Chok are must-try?' },
  { id: 'currency', icon: markRaw(Coins), title: 'Cambodia travel budget & USD vs Riel', prompt: 'What should I know about Cambodian currency, exchange rates, and tipping culture?' },
  { id: 'provinces', icon: markRaw(MapPin), title: '25 Provinces of Cambodia overview', prompt: 'Give an overview of the 25 administrative divisions of Cambodia with their top travel spots.' },
  { id: 'sunrise', icon: markRaw(Sun), title: 'Best time for Angkor Wat sunrise & weather', prompt: 'What is the best time and spot for Angkor Wat sunrise and best travel seasons?' }
];

const kmTopicsPool = [
  { id: 'angkor_wat', icon: markRaw(Landmark), title: 'ស្វែងយល់ពីប្រាសាទអង្គរវត្ត និងប្រវត្តិសាស្ត្រ', prompt: 'សូមរៀបរាប់អំពីប្រវត្តិសាស្ត្រ ស្ថាបត្យកម្ម និងកន្លែងមើលថ្ងៃរះស្អាតបំផុតនៅអង្គរវត្ត។' },
  { id: 'itinerary', icon: markRaw(Calendar), title: 'គម្រោងដើរលេង ៣ ថ្ងៃនៅសៀមរាប', prompt: 'រៀបចំគម្រោងដើរលេង ៣ ថ្ងៃនៅសៀមរាប រួមទាំងការស្នាក់នៅ ម្ហូបអាហារ និងកញ្ចប់ថវិកា។' },
  { id: 'phnom_penh', icon: markRaw(Landmark), title: 'ដើរលេងរាជធានីភ្នំពេញ និងព្រះបរមរាជវាំង', prompt: 'តើនៅភ្នំពេញមានកន្លែងកម្សាន្ត និងសារមន្ទីរប្រវត្តិសាស្ត្រណាខ្លះដែលគួរទៅទស្សនា?' },
  { id: 'islands', icon: markRaw(Palmtree), title: 'កោះរ៉ុង និងឆ្នេរខ្សាច់សកម្សាន្ត', prompt: 'ស្វែងយល់ពីដំណើរកម្សាន្តទៅកាន់កោះរ៉ុង និងកោះរ៉ុងសន្លឹម រួមទាំងអូប័រល្បឿនលឿន។' },
  { id: 'crab', icon: markRaw(Utensils), title: 'ក្តាមឆាម្រេចខ្ចីនៅកែប', prompt: 'តើក្តាមឆាម្រេចខ្ចីនៅកែប និងចម្ការម្រេចកំពតមានអ្វីពិសេស?' },
  { id: 'nature', icon: markRaw(MapPin), title: 'ឧទ្យានជាតិភ្នំបូកគោ ខេត្តកំពត', prompt: 'តើការឡើងកម្សាន្តលើភ្នំបូកគោមានតំបន់ទេសចរណ៍ និងសំណង់ប្រវត្តិសាស្ត្រណាខ្លះ?' },
  { id: 'battambang', icon: markRaw(Compass), title: 'ជិះឡូរីបាត់ដំបង និងទស្សនាល្អាងប្រចៀវ', prompt: 'សូមណែនាំដំណើរកម្សាន្តជិះឡូរី (Bamboo Train) និងមើលហ្វូងប្រចៀវនៅភ្នំសំពៅ បាត់ដំបង។' },
  { id: 'mondulkiri', icon: markRaw(MapPin), title: 'ទឹកធ្លាក់ប៊ូស្រា និងទេសចរណ៍មណ្ឌលគិរី', prompt: 'តើដំណើរកម្សាន្តទៅមណ្ឌលគិរី ទឹកធ្លាក់ប៊ូស្រា និងជម្រកដំរីមានអ្វីគួរចាប់អារម្មណ៍?' },
  { id: 'food', icon: markRaw(Utensils), title: 'ម្ហូបខ្មែរប្រពៃណី និងអាមុកត្រីមិនគួររំលង', prompt: 'តើម្ហូបខ្មែរប្រពៃណីណាខ្លះដែលមិនគួររំលង ដូចជាអាមុក ឡុកឡាក់ និងនំបញ្ចុក?' },
  { id: 'currency', icon: markRaw(Coins), title: 'ការចាយលុយដុល្លារ និងប្រាក់រៀល', prompt: 'តើការចាយលុយដុល្លារ និងប្រាក់រៀលនៅកម្ពុជាត្រូវដឹងអ្វីខ្លះ?' },
  { id: 'provinces', icon: markRaw(MapPin), title: 'រាជធានី-ខេត្តទាំង ២៥ នៃកម្ពុជា', prompt: 'សូមរៀបរាប់សង្ខេបអំពីរាជធានី-ខេត្តទាំង ២៥ នៅកម្ពុជា រួមទាំងសក្តានុពលទេសចរណ៍។' },
  { id: 'sunrise', icon: markRaw(Sun), title: 'ពេលវេលាល្អបំផុតមើលថ្ងៃរះអង្គរវត្ត', prompt: 'តើពេលវេលា និងទីតាំងណាដែលល្អបំផុតសម្រាប់ទស្សនាថ្ងៃរះនៅអង្គរវត្ត?' }
];

const displayTopicTitle = computed(() => {
  if (props.message.topic && props.message.topic.trim()) {
    return props.message.topic.trim();
  }
  return isKhmer.value ? 'សួរបន្តទៀត' : 'Keep exploring';
});

const formatTopic = (item) => {
  if (!item) return null;
  if (typeof item === 'object' && item.title && item.icon) return item;

  const str = String(item).trim();
  const isKm = hasKhmer.value || isKhmer.value;
  const pool = isKm ? kmTopicsPool : enTopicsPool;

  const matched = pool.find(p => p.prompt === str || p.title === str || str.toLowerCase().includes(p.title.toLowerCase()));
  if (matched) return matched;

  const s = str.toLowerCase();
  let icon = markRaw(Compass);
  if (s.includes('temple') || s.includes('angkor') || s.includes('palace') || s.includes('ប្រាសាទ') || s.includes('វាំង') || s.includes('វត្ត')) {
    icon = markRaw(Landmark);
  } else if (s.includes('crab') || s.includes('food') || s.includes('amok') || s.includes('dish') || s.includes('lok lak') || s.includes('eat') || s.includes('restaurant') || s.includes('ម្ហូប') || s.includes('ញ៉ាំ') || s.includes('ក្តាម')) {
    icon = markRaw(Utensils);
  } else if (s.includes('code') || s.includes('python') || s.includes('laravel') || s.includes('api') || s.includes('rag') || s.includes('vector') || s.includes('database') || s.includes('model') || s.includes('frontend') || s.includes('backend') || s.includes('កូដ') || s.includes('កម្មវិធី')) {
    icon = markRaw(Code);
  } else if (s.includes('math') || s.includes('gradient') || s.includes('calculus') || s.includes('algorithm') || s.includes('derivative') || s.includes('គណិត') || s.includes('ក្បួនដោះស្រាយ')) {
    icon = markRaw(Calculator);
  } else if (s.includes('business') || s.includes('startup') || s.includes('tax') || s.includes('gdt') || s.includes('camdx') || s.includes('register') || s.includes('moc') || s.includes('company') || s.includes('bakong') || s.includes('អាជីវកម្ម') || s.includes('ពន្ធ') || s.includes('ចុះបញ្ជី')) {
    icon = markRaw(Briefcase);
  } else if (s.includes('passport') || s.includes('visa') || s.includes('license') || s.includes('public service') || s.includes('ministry') || s.includes('gdi') || s.includes('mwt') || s.includes('លិខិតឆ្លងដែន') || s.includes('បើកបរ') || s.includes('សេវាសាធារណៈ') || s.includes('ក្រសួង')) {
    icon = markRaw(Building2);
  } else if (s.includes('school') || s.includes('university') || s.includes('bacii') || s.includes('education') || s.includes('scholarship') || s.includes('grade 12') || s.includes('សាលា') || s.includes('សាកលវិទ្យាល័យ') || s.includes('បាក់ឌុប') || s.includes('អាហារូបករណ៍') || s.includes('អប់រំ')) {
    icon = markRaw(GraduationCap);
  } else if (s.includes('translation') || s.includes('khmer language') || s.includes('orthography') || s.includes('chuon nath') || s.includes('dictionary') || s.includes('grammar') || s.includes('បកប្រែ') || s.includes('ភាសាខ្មែរ') || s.includes('អក្ខរាវិរុទ្ធ') || s.includes('វចនានុក្រម')) {
    icon = markRaw(Languages);
  } else if (s.includes('itinerary') || s.includes('day') || s.includes('festival') || s.includes('schedule') || s.includes('plan') || s.includes('គម្រោង') || s.includes('ថ្ងៃ') || s.includes('បុណ្យ') || s.includes('កាលវិភាគ')) {
    icon = markRaw(Calendar);
  } else if (s.includes('beach') || s.includes('island') || s.includes('koh rong') || s.includes('sea') || s.includes('resort') || s.includes('កោះ') || s.includes('ឆ្នេរ') || s.includes('សមុទ្រ')) {
    icon = markRaw(Palmtree);
  } else if (s.includes('currency') || s.includes('usd') || s.includes('riel') || s.includes('rate') || s.includes('cost') || s.includes('price') || s.includes('tip') || s.includes('budget') || s.includes('fee') || s.includes('ដុល្លារ') || s.includes('រៀល') || s.includes('តម្លៃ') || s.includes('ថ្លៃ') || s.includes('កម្រៃ')) {
    icon = markRaw(Coins);
  } else if (s.includes('sunrise') || s.includes('sunset') || s.includes('weather') || s.includes('season') || s.includes('sun') || s.includes('ថ្ងៃរះ') || s.includes('ថ្ងៃលិច') || s.includes('អាកាសធាតុ')) {
    icon = markRaw(Sun);
  } else if (s.includes('park') || s.includes('bokor') || s.includes('mountain') || s.includes('nature') || s.includes('place') || s.includes('spot') || s.includes('destination') || s.includes('province') || s.includes('tour') || s.includes('ឧទ្យាន') || s.includes('បូកគោ') || s.includes('ភ្នំ') || s.includes('ខេត្ត')) {
    icon = markRaw(MapPin);
  }

  let title = str
    .replace(/^(What is the best time and spot for |What is the best time of year to visit |What is the best |What are the top |What are the |What authentic |What should I know about |Tell me about |How do I travel |How much does |Can you suggest |Where can I |Where do I |Create a |តើ|រៀបចំ)/i, '')
    .replace(/\?$/, '')
    .trim();
  if (!title) title = str;

  return {
    id: str,
    icon,
    title,
    prompt: str
  };
};

const currentSuggestions = ref([]);
const isRefreshingSuggestions = ref(false);

const getFreshSuggestions = (excludeIds = []) => {
  if (isUser.value) return [];
  const rawBackend = (props.message.suggestions || []).map(formatTopic).filter(Boolean);
  if (rawBackend.length >= 4 && excludeIds.length === 0) {
    return rawBackend.slice(0, 4);
  }

  const isKm = hasKhmer.value || isKhmer.value;
  const pool = isKm ? kmTopicsPool : enTopicsPool;

  const allCandidates = [];
  const seenIds = new Set();

  for (const item of [...rawBackend, ...pool]) {
    const key = item.id || item.title;
    if (!seenIds.has(key)) {
      seenIds.add(key);
      allCandidates.push(item);
    }
  }

  const available = allCandidates.filter(item => !excludeIds.includes(item.id || item.title));
  const poolToUse = available.length >= 4 ? available : allCandidates;

  const shuffled = [...poolToUse].sort(() => 0.5 - Math.random());
  return shuffled.slice(0, 4);
};

const refreshSuggestions = async () => {
  if (isRefreshingSuggestions.value) return;
  isRefreshingSuggestions.value = true;
  try {
    const currentList = currentSuggestions.value.map(c => c.prompt || c.title);
    const res = await fetchChatSuggestions({
      message: props.message.userQuery || textContent.value.slice(0, 120),
      answer: textContent.value,
      session_id: props.message.session_id,
      language: props.language,
      refresh: true,
      exclude: currentList,
      history: []
    });

    if (res && res.suggestions && res.suggestions.length > 0) {
      if (res.topic) {
        props.message.topic = res.topic;
      }
      currentSuggestions.value = res.suggestions.map(formatTopic).filter(Boolean);
      return;
    }
  } catch (err) {
    console.warn('Could not refresh suggestions via server API:', err);
  } finally {
    if (!currentSuggestions.value || currentSuggestions.value.length < 4) {
      const currentIds = currentSuggestions.value.map(c => c.id || c.title);
      currentSuggestions.value = getFreshSuggestions(currentIds);
    }
    setTimeout(() => {
      isRefreshingSuggestions.value = false;
    }, 300);
  }
};

watch(
  () => [props.message.suggestions, props.language, hasKhmer.value],
  () => {
    if (!isUser.value) {
      currentSuggestions.value = getFreshSuggestions();
    }
  },
  { immediate: true }
);

const handleCopy = () => {
  navigator.clipboard.writeText(textContent.value);
  copied.value = true;
  setTimeout(() => {
    copied.value = false;
  }, 2000);
};

const handleFeedback = (type) => {
  feedback.value = feedback.value === type ? null : type;
};

const startEdit = () => {
  editText.value = textContent.value;
  isEditing.value = true;
  nextTick(() => {
    if (editTextareaRef.value) {
      editTextareaRef.value.focus();
      adjustEditHeight();
    }
  });
};

const cancelEdit = () => {
  isEditing.value = false;
  editText.value = '';
};

const adjustEditHeight = () => {
  nextTick(() => {
    if (editTextareaRef.value) {
      editTextareaRef.value.style.height = 'auto';
      editTextareaRef.value.style.height = `${Math.min(editTextareaRef.value.scrollHeight, 220)}px`;
    }
  });
};

const handleEditKeyDown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    saveEdit();
  } else if (e.key === 'Escape') {
    cancelEdit();
  }
};

const saveEdit = () => {
  const trimmed = editText.value.trim();
  if (!trimmed) return;
  emit('edit-message', {
    id: props.message.id,
    newText: trimmed,
    message: props.message,
  });
  isEditing.value = false;
};
</script>
