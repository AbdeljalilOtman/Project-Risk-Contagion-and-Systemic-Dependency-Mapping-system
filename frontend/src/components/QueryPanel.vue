<template>
  <div class="card">
    <h2 class="text-2xl font-bold mb-6 text-primary flex items-center gap-2">
      <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
        <path fill-rule="evenodd" d="M18 5v8a2 2 0 01-2 2h-5l-5 4v-4H4a2 2 0 01-2-2V5a2 2 0 012-2h12a2 2 0 012 2zm-11-1a1 1 0 11-2 0 1 1 0 012 0zm3 0a1 1 0 11-2 0 1 1 0 012 0zm3 0a1 1 0 11-2 0 1 1 0 012 0z" clip-rule="evenodd"/>
      </svg>
      Contagion Query
    </h2>

    <div class="mb-4">
      <label for="question" class="block text-sm font-semibold text-slate-300 mb-2">
        Ask a question about financial contagion:
      </label>
      <textarea
        id="question"
        v-model="question"
        class="input-field h-24 resize-none"
        placeholder="Example: If the automotive sector experiences a 20% downturn, which regional banks are most at risk?"
      ></textarea>
    </div>

    <div class="mb-5">
      <div class="flex items-center justify-between mb-2">
        <label for="max-hops" class="block text-sm font-semibold text-neutral-300">
          Contagion Depth
        </label>
        <span class="text-lg font-semibold text-neutral-100">{{ maxHops }} hop{{ maxHops !== 1 ? 's' : '' }}</span>
      </div>
      <input
        id="max-hops"
        v-model.number="maxHops"
        type="range"
        min="1"
        max="5"
        class="w-full h-2 bg-neutral-800 rounded-lg appearance-none cursor-pointer accent-neutral-200"
      />
      <p class="text-xs text-neutral-500 mt-2">How many relationship hops to analyze</p>
    </div>

    <div class="mb-5">
      <h3 class="text-sm font-semibold text-neutral-300 mb-3 flex items-center gap-2">
        <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z"/>
        </svg>
        Quick Examples:
      </h3>
      <div class="grid grid-cols-1 gap-2">
        <button
          v-for="example in examples"
          :key="example"
          @click="setQuestion(example)"
          class="text-left p-3 bg-neutral-900 hover:bg-neutral-800 border border-neutral-700 hover:border-neutral-500 rounded text-sm text-neutral-300 transition duration-200"
        >
          <span class="text-neutral-500">→</span> {{ example }}
        </button>
      </div>
    </div>

    <div class="flex gap-2">
      <button
        @click="submitQuery"
        :disabled="isLoading || !question.trim()"
        class="btn btn-primary flex-1 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
      >
        <svg v-if="!isLoading" class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M3 10a7 7 0 1114 0 7 7 0 01-14 0zm7-5a1 1 0 100 2 1 1 0 000-2zM5.05 7H3v2h2.05l.5 4h5v-2h-4.5l-.45-4zM14.95 7H13v4h5v-2h-4.05l-.5-2z" clip-rule="evenodd"/>
        </svg>
        {{ isLoading ? 'Analyzing...' : 'Submit Query' }}
      </button>
      <button
        @click="clearQuery"
        class="btn btn-secondary px-4"
        title="Clear query"
      >
        <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd"/>
        </svg>
      </button>
    </div>

    <div v-if="error" class="mt-4 p-4 bg-neutral-900 border border-neutral-700 text-neutral-300 rounded-lg flex items-start gap-3">
      <svg class="w-5 h-5 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
        <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
      </svg>
      <span>{{ error }}</span>
    </div>
  </div>
</template>

<script>
import { ref } from 'vue'

export default {
  name: 'QueryPanel',
  emits: ['query-submitted'],
  setup(props, { emit }) {
    const question = ref('')
    const maxHops = ref(3)
    const isLoading = ref(false)
    const error = ref('')

    const examples = [
      'If the automotive sector experiences a 20% downturn, which regional banks are most at risk?',
      'Which institutions are most exposed to commercial real estate sector downturns?',
      'If financial services weaken, which companies are most vulnerable?',
      'What are the contagion paths from industrial sector shocks to regional institutions?',
    ]

    const submitQuery = async () => {
      if (!question.value.trim()) return

      error.value = ''
      isLoading.value = true

      try {
        emit('query-submitted', {
          question: question.value,
          maxHops: maxHops.value,
        })
      } catch (err) {
        error.value = err.message
      } finally {
        isLoading.value = false
      }
    }

    const setQuestion = (example) => {
      question.value = example
    }

    const clearQuery = () => {
      question.value = ''
      error.value = ''
    }

    return {
      question,
      maxHops,
      isLoading,
      error,
      examples,
      submitQuery,
      setQuestion,
      clearQuery,
    }
  },
}
</script>
