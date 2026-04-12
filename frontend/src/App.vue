<template>
  <div class="min-h-screen text-neutral-100">
    <!-- Header -->
    <header class="sticky top-0 z-40 bg-black/85 backdrop-blur-md border-b border-neutral-800">
      <div class="max-w-7xl mx-auto px-4 py-5">
        <div class="flex items-center justify-between">
          <div>
            <h1 class="text-4xl font-semibold tracking-tight text-white">
              GraphRAG Finance
            </h1>
            <p class="text-sm text-neutral-400 mt-1">
              Financial Risk Contagion Analysis System
            </p>
          </div>
          <div class="text-right">
            <div class="text-sm text-neutral-500 font-medium">
              {{ new Date().toLocaleDateString() }}
            </div>
          </div>
        </div>
      </div>
    </header>

    <!-- Main Content -->
    <main class="max-w-7xl mx-auto px-4 py-8">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <!-- Left Sidebar - Controls -->
        <div class="lg:col-span-4 xl:col-span-3 space-y-5">
          <!-- Status Panel -->
          <StatusPanel @data-ingested="refreshGraphData" />
        </div>

        <!-- Main Content Area - Tabs -->
        <div class="lg:col-span-8 xl:col-span-9">
          <!-- Tab Navigation -->
          <div class="flex gap-2 mb-4 bg-black/40 p-2 rounded-xl border border-neutral-800">
            <button
              @click="activeTab = 'results'"
              :class="[
                'flex-1 px-6 py-2.5 rounded-lg font-medium transition-all duration-200 flex items-center justify-center gap-2',
                activeTab === 'results'
                  ? 'bg-white text-black shadow'
                  : 'text-neutral-400 hover:text-neutral-100 bg-neutral-900/60'
              ]"
            >
              <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M3 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z" clip-rule="evenodd"/>
              </svg>
              Results
            </button>
            <button
              @click="activeTab = 'graph'"
              :class="[
                'flex-1 px-6 py-2.5 rounded-lg font-medium transition-all duration-200 flex items-center justify-center gap-2',
                activeTab === 'graph'
                  ? 'bg-white text-black shadow'
                  : 'text-neutral-400 hover:text-neutral-100 bg-neutral-900/60'
              ]"
            >
              <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path d="M9 3.5a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zm0 7a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zm6-7a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zm0 7a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zm6-7a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zm0 7a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0z"/>
              </svg>
              Knowledge Graph
            </button>
          </div>

          <!-- Tab Content -->
          <div class="bg-neutral-950/85 border border-neutral-800 rounded-xl shadow-2xl overflow-hidden">
            <!-- Results Tab -->
            <div v-show="activeTab === 'results'" class="p-5 lg:p-6" style="height: 700px; overflow-y: auto;">
              <div style="height: 640px; display: flex; flex-direction: column;">
                <ResultsPanel
                  :results="queryResults"
                  :is-loading="isLoadingQuery"
                  @query-submitted="handleQuery"
                />
              </div>
            </div>

            <!-- Graph Tab -->
            <div v-show="activeTab === 'graph'" class="p-5 lg:p-6">
              <div class="bg-black rounded-xl overflow-hidden border border-neutral-800" style="height: 700px">
                <GraphVisualizer
                  :nodes="graphData.nodes"
                  :edges="graphData.edges"
                  :highlighted-node-ids="highlightedNodes"
                />
              </div>
            </div>
          </div>

          <!-- Graph Stats -->
          <div class="mt-4 grid grid-cols-3 gap-3">
            <div class="bg-neutral-950 border border-neutral-800 rounded-xl p-4 text-center">
              <p class="text-neutral-500 text-xs uppercase tracking-wide">Nodes</p>
              <p class="text-2xl font-semibold text-neutral-100">{{ graphData.nodes.length }}</p>
            </div>
            <div class="bg-neutral-950 border border-neutral-800 rounded-xl p-4 text-center">
              <p class="text-neutral-500 text-xs uppercase tracking-wide">Edges</p>
              <p class="text-2xl font-semibold text-neutral-100">{{ graphData.edges.length }}</p>
            </div>
            <div class="bg-neutral-950 border border-neutral-800 rounded-xl p-4 text-center">
              <p class="text-neutral-500 text-xs uppercase tracking-wide">Density</p>
              <p class="text-2xl font-semibold text-neutral-100">{{ graphDensity }}%</p>
            </div>
          </div>
        </div>
      </div>
    </main>

    <!-- Footer -->
    <footer class="bg-black/50 border-t border-neutral-800 mt-10">
      <div class="max-w-7xl mx-auto px-4 py-6 text-center text-sm text-neutral-500">
        <p>
          GraphRAG Finance v0.3.0 • Built with FastAPI, Vue.js 3, and Cytoscape.js
        </p>
      </div>
    </footer>
  </div>
</template>

<script>
import { ref, reactive, onMounted, computed } from 'vue'
import GraphVisualizer from './components/GraphVisualizer.vue'
import ResultsPanel from './components/ResultsPanel.vue'
import StatusPanel from './components/StatusPanel.vue'
import { apiService } from './services/api'

export default {
  name: 'App',
  components: {
    GraphVisualizer,
    ResultsPanel,
    StatusPanel,
  },
  setup() {
    const graphData = reactive({
      nodes: [],
      edges: [],
    })
    const queryResults = ref(null)
    const highlightedNodes = ref([])
    const isLoadingQuery = ref(false)
    const activeTab = ref('results')

    const graphDensity = computed(() => {
      if (graphData.nodes.length < 2) return '0'
      const maxPossibleEdges = (graphData.nodes.length * (graphData.nodes.length - 1)) / 2
      const density = (graphData.edges.length / maxPossibleEdges) * 100
      return density.toFixed(1)
    })

    const refreshGraphData = async () => {
      try {
        const data = await apiService.getGraphData()
        graphData.nodes = data.nodes
        graphData.edges = data.edges
      } catch (error) {
        console.error('Failed to refresh graph data:', error)
      }
    }

    const handleQuery = async (queryData) => {
      isLoadingQuery.value = true
      highlightedNodes.value = []
      activeTab.value = 'results' // Switch to results tab

      try {
        const result = await apiService.submitQuery(
          queryData.question,
          queryData.maxHops
        )
        queryResults.value = result

        // Highlight top institutions in graph
        if (result.top_institutions.length > 0) {
          highlightedNodes.value = result.top_institutions.map((inst) => inst.key)
        }
      } catch (error) {
        queryResults.value = {
          answer: `Error: ${error.message}`,
          top_institutions: [],
          paths: [],
          supporting_chunks: [],
        }
      } finally {
        isLoadingQuery.value = false
      }
    }

    onMounted(async () => {
      await refreshGraphData()
    })

    return {
      graphData,
      queryResults,
      highlightedNodes,
      isLoadingQuery,
      activeTab,
      graphDensity,
      handleQuery,
      refreshGraphData,
    }
  },
}
</script>

<style scoped>
@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

[v-show] {
  animation: fadeIn 0.25s ease-out;
}
</style>
