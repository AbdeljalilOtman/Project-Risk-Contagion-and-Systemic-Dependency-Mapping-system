<template>
  <div class="h-full flex flex-col gap-3">
    <div class="chat-header">
      <div class="chat-blob" aria-hidden="true"></div>
      <div>
        <p class="chat-header-title">AI Contagion Analyst <span class="llm-chip">LLM</span></p>
        <p class="chat-header-subtitle">Ask, analyze, and trace risk pathways in one conversation</p>
      </div>
    </div>

    <div class="chat-stream custom-scrollbar">
      <div class="chat-message chat-message-user animate-slide-in" v-if="lastQuestion">
        <div class="message-label">You</div>
        <p class="message-text">{{ lastQuestion }}</p>
      </div>

      <div class="chat-message chat-message-assistant animate-slide-in" v-if="isLoading">
        <div class="message-label">LLM</div>
        <LLMAnimation message="Analyzing contagion pathways..." />
      </div>

      <div v-if="!isLoading && !results" class="empty-state">
        <svg class="w-14 h-14 mx-auto text-neutral-600 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
        </svg>
        <p class="text-neutral-300 text-base">Start a query to chat with the LLM</p>
      </div>

      <div class="chat-message chat-message-assistant animate-slide-in" v-if="!isLoading && results">
        <div class="message-label">LLM</div>
        <div class="message-card">
          <div class="markdown-body" v-html="renderedAnswer"></div>
        </div>
        <div v-if="results.execution_time_ms" class="timing-text">
          Analyzed in {{ (results.execution_time_ms / 1000).toFixed(2) }}s
        </div>
      </div>

      <div class="meta-grid" v-if="!isLoading && results">
        <div class="meta-card" v-if="results.sector_key">
          <p class="meta-title">Sector</p>
          <p class="meta-value text-emerald-300">{{ results.sector_name || results.sector_key }}</p>
        </div>
        <div class="meta-card" v-if="results.top_institutions && results.top_institutions.length">
          <p class="meta-title">Most At Risk</p>
          <p class="meta-value text-red-300">{{ results.top_institutions[0].name }}</p>
        </div>
        <div class="meta-card" v-if="results.paths && results.paths.length">
          <p class="meta-title">Pathways</p>
          <p class="meta-value text-blue-300">{{ results.paths.length }} traced</p>
        </div>
      </div>
    </div>

    <div class="chat-composer">
      <div class="composer-controls">
        <label for="max-hops" class="composer-label">Depth</label>
        <input
          id="max-hops"
          v-model.number="maxHops"
          type="range"
          min="1"
          max="5"
          class="composer-range"
        />
        <span class="composer-depth">{{ maxHops }}</span>
      </div>

      <div class="composer-row">
        <textarea
          v-model="question"
          class="composer-input"
          rows="3"
          placeholder="Ask about contagion risk, vulnerable institutions, and transmission paths..."
          @keydown.enter.exact.prevent="submitQuery"
        ></textarea>
        <button class="composer-send" :disabled="isLoading || !question.trim()" @click="submitQuery">
          {{ isLoading ? 'Analyzing...' : 'Send' }}
        </button>
      </div>

      <div class="quick-prompts">
        <button
          v-for="example in examples"
          :key="example"
          class="quick-prompt"
          @click="setQuestion(example)"
        >
          {{ example }}
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import { marked } from 'marked'
import LLMAnimation from './LLMAnimation.vue'

export default {
  name: 'ResultsPanel',
  components: {
    LLMAnimation
  },
  emits: ['query-submitted'],
  props: {
    results: {
      type: Object,
      default: null
    },
    isLoading: {
      type: Boolean,
      default: false
    }
  },
  data() {
    return {
      question: '',
      lastQuestion: '',
      maxHops: 3,
      examples: [
        'If financial services weaken, which institutions become most vulnerable?',
        'Trace contagion paths from sector shock to regional banks.',
        'Which counterparties create second-order risk propagation?'
      ]
    }
  },
  computed: {
    renderedAnswer() {
      const raw = this.results && this.results.answer ? this.results.answer : ''
      if (!raw) return ''
      return marked.parse(raw, {
        gfm: true,
        breaks: true
      })
    }
  },
  methods: {
    setQuestion(value) {
      this.question = value
    },
    submitQuery() {
      if (this.isLoading || !this.question.trim()) {
        return
      }

      this.lastQuestion = this.question.trim()
      this.$emit('query-submitted', {
        question: this.lastQuestion,
        maxHops: this.maxHops
      })
      this.question = ''
    }
  }
}
</script>

<style scoped>
.chat-stream {
  flex: 1;
  overflow-y: auto;
  border: 1px solid #262626;
  border-radius: 0.85rem;
  background: linear-gradient(180deg, rgba(15, 15, 15, 0.9) 0%, rgba(8, 8, 8, 0.92) 100%);
  padding: 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.chat-message {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.chat-message-user {
  align-items: flex-end;
}

.chat-message-assistant {
  align-items: flex-start;
}

.message-label {
  font-size: 0.68rem;
  color: #8f8f8f;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.message-text {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.45;
  color: #f3f4f6;
  background: #121212;
  border: 1px solid #303030;
  border-radius: 0.8rem;
  border-top-right-radius: 0.15rem;
  padding: 0.7rem 0.9rem;
  max-width: 88%;
}

.message-card {
  max-width: 100%;
  width: 100%;
  background: #0f0f0f;
  border: 1px solid #2a2a2a;
  border-radius: 0.85rem;
  border-top-left-radius: 0.2rem;
  padding: 0.85rem 0.95rem;
}

.timing-text {
  font-size: 0.72rem;
  color: #8b8b8b;
  margin-left: 0.1rem;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 230px;
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.55rem;
}

.meta-card {
  background: #101010;
  border: 1px solid #292929;
  border-radius: 0.7rem;
  padding: 0.55rem 0.65rem;
}

.meta-title {
  margin: 0;
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #808080;
}

.meta-value {
  margin: 0.18rem 0 0;
  font-size: 0.82rem;
  font-weight: 600;
}

.chat-composer {
  border: 1px solid #2b2b2b;
  border-radius: 0.85rem;
  background: #0d0d0d;
  padding: 0.7rem;
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
}

.composer-controls {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}

.composer-label {
  font-size: 0.7rem;
  color: #9a9a9a;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.composer-range {
  flex: 1;
  accent-color: #d4d4d4;
}

.composer-depth {
  color: #f5f5f5;
  font-size: 0.75rem;
  width: 1.2rem;
  text-align: right;
}

.composer-row {
  display: flex;
  gap: 0.6rem;
  align-items: flex-end;
}

.composer-input {
  width: 100%;
  resize: none;
  background: #151515;
  border: 1px solid #2d2d2d;
  border-radius: 0.7rem;
  color: #f1f5f9;
  padding: 0.6rem 0.75rem;
  font-size: 0.88rem;
  line-height: 1.45;
  min-height: 70px;
}

.composer-input:focus {
  outline: none;
  border-color: #4b5563;
}

.composer-send {
  height: 2.4rem;
  padding: 0 0.95rem;
  border: 1px solid #3b3b3b;
  border-radius: 0.7rem;
  background: #f3f4f6;
  color: #050505;
  font-weight: 600;
  font-size: 0.82rem;
}

.composer-send:disabled {
  opacity: 0.55;
}

.quick-prompts {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.quick-prompt {
  border: 1px solid #2f2f2f;
  border-radius: 999px;
  background: #151515;
  color: #c5c5c5;
  padding: 0.26rem 0.58rem;
  font-size: 0.72rem;
}

.quick-prompt:hover {
  background: #1b1b1b;
  color: #f1f5f9;
}

.chat-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 0.9rem;
  border: 1px solid #262626;
  border-radius: 0.75rem;
  background: rgba(11, 11, 11, 0.9);
}

.chat-header-title {
  color: #f1f1f1;
  font-size: 0.9rem;
  font-weight: 600;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.chat-header-subtitle {
  color: #7f7f7f;
  font-size: 0.75rem;
  margin: 0;
}

.chat-blob {
  width: 24px;
  height: 24px;
  background: radial-gradient(circle at 30% 30%, #ffffff 0%, #b4b4b4 34%, #525252 70%, #2f2f2f 100%);
  box-shadow: 0 0 16px rgba(255, 255, 255, 0.18);
  animation: blobMove 3.8s ease-in-out infinite;
}

.llm-chip {
  font-size: 0.62rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #e0e7ff;
  background: rgba(59, 130, 246, 0.2);
  border: 1px solid rgba(96, 165, 250, 0.45);
  border-radius: 999px;
  padding: 0.1rem 0.45rem;
}

.section-card {
  background: linear-gradient(180deg, rgba(24, 24, 24, 0.95) 0%, rgba(14, 14, 14, 0.96) 100%);
}

.section-head {
  background: rgba(16, 16, 16, 0.6);
}

.answer-content {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.answer-heading {
  color: #e5e7eb;
  font-size: 0.82rem;
  font-weight: 600;
  margin: 0.1rem 0 0;
}

.answer-paragraph {
  color: #e5e7eb;
  line-height: 1.55;
  font-size: 0.87rem;
  margin: 0;
}

.answer-bullet-row {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
}

.answer-bullet-dot {
  width: 0.35rem;
  height: 0.35rem;
  border-radius: 999px;
  margin-top: 0.42rem;
  background: #93c5fd;
  flex-shrink: 0;
}

.answer-bullet-text {
  color: #d1d5db;
  line-height: 1.5;
  font-size: 0.84rem;
  margin: 0;
}

.custom-scrollbar::-webkit-scrollbar {
  width: 6px;
}

.custom-scrollbar::-webkit-scrollbar-track {
  background: transparent;
}

.custom-scrollbar::-webkit-scrollbar-thumb {
  background: #3f3f3f;
  border-radius: 3px;
}

.custom-scrollbar::-webkit-scrollbar-thumb:hover {
  background: #5c5c5c;
}

.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4) {
  color: #f8fafc;
  margin: 0.55rem 0 0.4rem;
  font-weight: 700;
  line-height: 1.35;
}

.markdown-body :deep(h1) { font-size: 1rem; }
.markdown-body :deep(h2) { font-size: 0.95rem; }
.markdown-body :deep(h3) { font-size: 0.9rem; }
.markdown-body :deep(h4) { font-size: 0.85rem; }

.markdown-body :deep(p) {
  margin: 0.35rem 0;
  color: #e5e7eb;
  line-height: 1.58;
  font-size: 0.88rem;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  margin: 0.35rem 0 0.45rem 1.15rem;
  color: #d1d5db;
}

.markdown-body :deep(li) {
  margin: 0.16rem 0;
  line-height: 1.5;
}

.markdown-body :deep(code) {
  background: #1f2937;
  color: #e2e8f0;
  border-radius: 0.3rem;
  padding: 0.05rem 0.28rem;
  font-size: 0.78rem;
}

.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 0.5rem 0;
  font-size: 0.79rem;
}

.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid #2f2f2f;
  padding: 0.34rem 0.45rem;
  text-align: left;
  vertical-align: top;
}

.markdown-body :deep(th) {
  background: #171717;
  color: #f3f4f6;
  font-weight: 600;
}

.markdown-body :deep(td) {
  color: #d1d5db;
}

@keyframes slideInUp {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.animate-slide-in {
  animation: slideInUp 0.5s ease-out;
}

@keyframes blobMove {
  0% {
    border-radius: 53% 47% 58% 42% / 44% 42% 58% 56%;
    transform: scale(1) translateY(0px);
  }
  50% {
    border-radius: 36% 64% 44% 56% / 62% 38% 62% 38%;
    transform: scale(1.05) translateY(-1px);
  }
  100% {
    border-radius: 53% 47% 58% 42% / 44% 42% 58% 56%;
    transform: scale(1) translateY(0px);
  }
}
</style>
