import { apiUrl, parseApiError } from './reports'

export interface Stats {
  method: string
  name: string
  num_requests: number
  num_failures: number
  total_rps: number
  avg_response_time: number | null
  p95: number | null
  p99: number | null
}

export interface LocustReport {
  id: string
  name: string
  host: string | null
  locustfile: string
  size: number
  start_time: string
  end_time: string
  created_at: string
  total: Stats
  peak_users: number | null
  peak_rps: number | null
}

export interface LocustDashboard extends LocustReport {
  requests: Stats[]
  failures: { method: string; name: string; error: string; occurrences: number }[]
  exceptions: { msg: string; count: number }[]
}

export const locustUrl = (path = '') => apiUrl('/api/locust/reports' + path)

async function request<T>(path = '', options?: RequestInit): Promise<T> {
  const response = await fetch(locustUrl(path), options)
  if (!response.ok) throw new Error(await parseApiError(response, 'Не удалось обработать отчёт Locust'))
  return response.json()
}

export const listLocust = () => request<LocustReport[]>()
export const loadDashboard = (id: string) => request<LocustDashboard>('/' + id + '/dashboard')
export const deleteLocust = (id: string) => request('/' + id, { method: 'DELETE' })
export function uploadLocust(file: File) {
  const body = new FormData()
  body.append('file', file)
  return request<{ id: string }>('/upload', { method: 'POST', body })
}
