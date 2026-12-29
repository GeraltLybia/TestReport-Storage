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

export interface Endpoint {
  method: string
  name: string
}

export interface Scenario {
  tasks_by_class: Record<string, string[]>
}

export interface LocustRun
  extends
    Scenario,
    Pick<LocustReport, 'id' | 'name' | 'host' | 'locustfile' | 'start_time' | 'end_time' | 'peak_users'>,
    Pick<Stats, 'num_requests' | 'num_failures' | 'avg_response_time' | 'total_rps' | 'p95' | 'p99'> {
  has_html: boolean
  rate: number | null
}

interface Totals {
  num_requests: number
  num_failures: number
  rate: number | null
  avg: number | null
}

interface Operation extends Totals, Scenario, Endpoint {
  host: string | null
  count: number
  p95: number | null
  delta: number | null
}

export interface LocustAnalytics {
  indexed: number
  hosts: string[]
  classes: string[]
  tasks: string[]
  endpoints: Endpoint[]
  max_run_rps: number | null
  total: Totals
  failed_runs: number
  peak_rps: number | null
  peak_users: number | null
  runs: LocustRun[]
  operations: Operation[]
  issues: { message: string; runs: number; count: number }[]
}

export const locustUrl = (path = '') => apiUrl('/api/locust/reports' + path)

async function request<T>(path = '', options?: RequestInit): Promise<T> {
  const response = await fetch(locustUrl(path), options)
  if (!response.ok) throw new Error(await parseApiError(response, 'Не удалось обработать отчёт Locust'))
  return response.json()
}

export const listLocust = () => request<LocustReport[]>()
export function loadLocustDashboard(params: URLSearchParams, signal: AbortSignal) {
  return request<LocustAnalytics>('/dashboard?' + params.toString(), { signal })
}
export const deleteLocust = (id: string) => request('/' + id, { method: 'DELETE' })
export function uploadLocust(file: File) {
  const body = new FormData()
  body.append('file', file)
  return request<{ id: string }>('/upload', { method: 'POST', body })
}
