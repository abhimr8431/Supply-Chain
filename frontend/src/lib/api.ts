import axios from 'axios'

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 15000,
})

export const api = {
  getHealth: async () => (await client.get('/health')).data,
  getMetrics: async () => (await client.get('/compare')).data,
  getForecasts: async () => (await client.get('/runs')).data,
  getDisruptions: async () => (await client.get('/data/status')).data,
  getGraph: async () => (await client.get('/graph')).data,
}

export default client

