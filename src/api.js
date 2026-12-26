const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
  })
  const body = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(body.detail || `API request failed (${response.status})`)
  return body
}

export const api = {
  health: () => request('/api/v1/health'),
  processing: () => request('/api/v1/processing/status'),
  detections: () => request('/api/v1/detections'),
  events: () => request('/api/v1/risk/events?limit=50'),
  device: () => request('/api/v1/devices'),
  start: (source) => request('/api/v1/processing/start', { method: 'POST', body: JSON.stringify({ source }) }),
  stop: () => request('/api/v1/processing/stop', { method: 'POST' }),
  clearWarning: () => request('/api/v1/warnings/commands', {
    method: 'POST', body: JSON.stringify({ state: 'CLEAR' }),
  }),
}
