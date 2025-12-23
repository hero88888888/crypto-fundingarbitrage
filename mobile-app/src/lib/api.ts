import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080'

class ApiClient {
  private token: string | null = null

  constructor() {
    // Load token from localStorage if available
    if (typeof window !== 'undefined') {
      this.token = localStorage.getItem('auth_token')
    }
  }

  setToken(token: string) {
    this.token = token
    if (typeof window !== 'undefined') {
      localStorage.setItem('auth_token', token)
    }
  }

  clearToken() {
    this.token = null
    if (typeof window !== 'undefined') {
      localStorage.removeItem('auth_token')
    }
  }

  private getHeaders() {
    return {
      'Content-Type': 'application/json',
      ...(this.token ? { Authorization: `Bearer ${this.token}` } : {})
    }
  }

  async login(username: string, password: string) {
    const response = await axios.post(`${API_URL}/api/auth/login`, {
      username,
      password
    })
    this.setToken(response.data.token)
    return response.data
  }

  async getMetrics() {
    const response = await axios.get(`${API_URL}/api/metrics`, {
      headers: this.getHeaders()
    })
    return response.data
  }

  async getPositions() {
    const response = await axios.get(`${API_URL}/api/positions`, {
      headers: this.getHeaders()
    })
    return response.data
  }

  async getOpportunities(minSpread?: number) {
    const params = minSpread ? { min_spread: minSpread } : {}
    const response = await axios.get(`${API_URL}/api/opportunities`, {
      headers: this.getHeaders(),
      params
    })
    return response.data
  }

  async getAlerts(limit: number = 50) {
    const response = await axios.get(`${API_URL}/api/alerts`, {
      headers: this.getHeaders(),
      params: { limit }
    })
    return response.data
  }

  async executeTradeSignal(signal: {
    symbol: string
    action: string
    size: number
    max_slippage_bps?: number
  }) {
    const response = await axios.post(`${API_URL}/api/trade/signal`, signal, {
      headers: this.getHeaders()
    })
    return response.data
  }

  async getPerformanceHistory(days: number = 30) {
    const response = await axios.get(`${API_URL}/api/performance/history`, {
      headers: this.getHeaders(),
      params: { days }
    })
    return response.data
  }

  async getSettings() {
    const response = await axios.get(`${API_URL}/api/settings`, {
      headers: this.getHeaders()
    })
    return response.data
  }

  async updateSettings(settings: Record<string, any>) {
    const response = await axios.post(`${API_URL}/api/settings`, settings, {
      headers: this.getHeaders()
    })
    return response.data
  }
}

export const api = new ApiClient()
export default api
