<template>
  <div class="card">
    <h2 class="text-2xl font-bold mb-6 text-primary flex items-center gap-2">
      <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
        <path fill-rule="evenodd" d="M17.778 8.222c-4.296-4.296-11.26-4.296-15.556 0A1 1 0 01.808 6.808c4.76-4.76 12.624-4.76 17.384 0a1 1 0 01-1.414 1.414zM14.95 11.05a7 7 0 00-9.9 0 1 1 0 01-1.414-1.414 9 9 0 0112.728 0 1 1 0 01-1.414 1.414zM12.12 13.88a3 3 0 00-4.242 0 1 1 0 01-1.415-1.415 5 5 0 017.072 0 1 1 0 01-1.415 1.415zM9 16a1 1 0 11-2 0 1 1 0 012 0z" clip-rule="evenodd"/>
      </svg>
      System Status
    </h2>

    <!-- Health Status -->
    <div class="mb-6 p-4 bg-neutral-900 rounded-lg border border-neutral-700">
      <div class="flex items-center gap-3">
        <div :class="['w-4 h-4 rounded-full animate-pulse', healthStatus === 'ok' ? 'bg-neutral-100' : 'bg-neutral-500']"></div>
        <div>
          <p class="text-sm text-neutral-500">API Status</p>
          <p class="font-bold text-slate-100">
            {{ healthStatus === 'ok' ? '✓ Operational' : '✗ Unavailable' }}
          </p>
        </div>
      </div>
    </div>

    <!-- Graph Statistics -->
    <div v-if="stats" class="mb-6 p-4 bg-neutral-900 rounded-lg border border-neutral-700">
      <h3 class="font-bold text-neutral-200 mb-4 flex items-center gap-2">
        <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path d="M2 11a1 1 0 011-1h2a1 1 0 011 1v5a1 1 0 01-1 1H3a1 1 0 01-1-1v-5zM8 7a1 1 0 011-1h2a1 1 0 011 1v9a1 1 0 01-1 1H9a1 1 0 01-1-1V7zM14 4a1 1 0 011-1h2a1 1 0 011 1v12a1 1 0 01-1 1h-2a1 1 0 01-1-1V4z"/>
        </svg>
        Graph Statistics
      </h3>
      <div class="grid grid-cols-2 gap-4 mb-3">
        <div class="text-center">
          <div class="text-3xl font-semibold text-neutral-100">{{ stats.total_nodes }}</div>
          <div class="text-xs text-neutral-500 mt-1">Nodes</div>
        </div>
        <div class="text-center">
          <div class="text-3xl font-semibold text-neutral-100">{{ stats.total_edges }}</div>
          <div class="text-xs text-neutral-500 mt-1">Edges</div>
        </div>
      </div>
      <div class="pt-3 border-t border-neutral-800 text-xs text-neutral-300 space-y-1">
        <div v-for="(count, type) in stats.node_counts" :key="`node-${type}`" class="flex justify-between">
          <span class="capitalize">{{ type }}:</span>
          <span class="font-semibold text-neutral-100">{{ count }}</span>
        </div>
      </div>
    </div>

    <!-- Data Management -->
    <div class="space-y-2 mb-6">
      <h3 class="font-bold text-neutral-300 mb-3 flex items-center gap-2 text-sm">
        <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path d="M4 3a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V5a2 2 0 00-2-2H4zm12 12H4l4-8 3 6 2-4 3 6z"/>
        </svg>
        Data Management
      </h3>
      <button
        @click="ingestDemo"
        :disabled="isIngesting"
        class="w-full btn btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 text-sm"
      >
        <svg v-if="!isIngesting" class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M4 4a2 2 0 00-2 2v4a1 1 0 001 1h12a1 1 0 01.82.455l2.853 4.7a1 1 0 11-1.64 1.09L15.95 10H4a2 2 0 01-2-2V6a2 2 0 012-2h12a2 2 0 012 2v2a1 1 0 11-2 0V6H4z" clip-rule="evenodd"/>
        </svg>
        {{ isIngesting ? 'Ingesting...' : 'Load Demo Data' }}
      </button>
      <button
        @click="resetGraph"
        :disabled="isResetting"
        class="w-full btn btn-secondary disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 text-sm border border-slate-600"
      >
        <svg v-if="!isResetting" class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clip-rule="evenodd"/>
        </svg>
        {{ isResetting ? 'Resetting...' : 'Clear All Data' }}
      </button>
    </div>

    <!-- Messages -->
    <div v-if="successMessage" class="p-4 bg-neutral-900 border border-neutral-700 text-neutral-200 rounded-lg text-sm flex items-start gap-3">
      <svg class="w-5 h-5 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
        <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/>
      </svg>
      <span>{{ successMessage }}</span>
    </div>
    <div v-if="errorMessage" class="p-4 bg-neutral-900 border border-neutral-700 text-neutral-200 rounded-lg text-sm flex items-start gap-3">
      <svg class="w-5 h-5 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
        <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd"/>
      </svg>
      <span>{{ errorMessage }}</span>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { apiService } from '../services/api'

export default {
  name: 'StatusPanel',
  emits: ['data-ingested'],
  setup(props, { emit }) {
    const healthStatus = ref('unknown')
    const stats = ref(null)
    const isIngesting = ref(false)
    const isResetting = ref(false)
    const successMessage = ref('')
    const errorMessage = ref('')

    const checkHealth = async () => {
      try {
        const result = await apiService.healthCheck()
        healthStatus.value = result.status
      } catch (error) {
        healthStatus.value = 'error'
      }
    }

    const fetchStats = async () => {
      try {
        stats.value = await apiService.getStats()
      } catch (error) {
        console.error('Failed to fetch stats:', error)
      }
    }

    const ingestDemo = async () => {
      isIngesting.value = true
      errorMessage.value = ''
      successMessage.value = ''

      try {
        const result = await apiService.ingestDemo()
        successMessage.value = `Ingested ${result.relationships_added} relationships successfully!`
        await fetchStats()
        emit('data-ingested')
      } catch (error) {
        errorMessage.value = error.message
      } finally {
        isIngesting.value = false
      }
    }

    const resetGraph = async () => {
      if (!confirm('Are you sure you want to clear all data? This cannot be undone.')) {
        return
      }

      isResetting.value = true
      errorMessage.value = ''
      successMessage.value = ''

      try {
        await apiService.resetGraph()
        successMessage.value = 'Graph reset successfully!'
        await fetchStats()
        emit('data-ingested')
      } catch (error) {
        errorMessage.value = error.message
      } finally {
        isResetting.value = false
      }
    }

    onMounted(async () => {
      await checkHealth()
      await fetchStats()
    })

    return {
      healthStatus,
      stats,
      isIngesting,
      isResetting,
      successMessage,
      errorMessage,
      ingestDemo,
      resetGraph,
    }
  },
}
</script>
