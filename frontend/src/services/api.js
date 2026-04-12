import axios from 'axios'

const API_BASE_URL = 'http://localhost:8000/api'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const apiService = {
  // Health check
  async healthCheck() {
    try {
      const response = await apiClient.get('/health')
      return response.data
    } catch (error) {
      throw new Error(`Health check failed: ${error.message}`)
    }
  },

  // Get all sectors
  async getSectors() {
    try {
      const response = await apiClient.get('/sectors')
      return response.data.sectors
    } catch (error) {
      throw new Error(`Failed to fetch sectors: ${error.message}`)
    }
  },

  // Submit a query
  async submitQuery(question, maxHops = 3) {
    try {
      const response = await apiClient.post('/query', {
        question,
        max_hops: maxHops,
      })
      return response.data
    } catch (error) {
      throw new Error(`Query failed: ${error.message}`)
    }
  },

  // Get graph data for visualization
  async getGraphData() {
    try {
      const response = await apiClient.get('/graph')
      return response.data
    } catch (error) {
      throw new Error(`Failed to fetch graph data: ${error.message}`)
    }
  },

  // Get graph statistics
  async getStats() {
    try {
      const response = await apiClient.get('/stats')
      return response.data
    } catch (error) {
      throw new Error(`Failed to fetch stats: ${error.message}`)
    }
  },

  // Ingest demo data
  async ingestDemo() {
    try {
      const response = await apiClient.post('/ingest', {
        type: 'demo',
      })
      return response.data
    } catch (error) {
      throw new Error(`Ingestion failed: ${error.message}`)
    }
  },

  // Reset graph
  async resetGraph() {
    try {
      const response = await apiClient.post('/graph/reset')
      return response.data
    } catch (error) {
      throw new Error(`Reset failed: ${error.message}`)
    }
  },

  // Initialize schema
  async initSchema() {
    try {
      const response = await apiClient.post('/graph/init-schema')
      return response.data
    } catch (error) {
      throw new Error(`Schema initialization failed: ${error.message}`)
    }
  },
}
