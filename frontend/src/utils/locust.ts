import type { Endpoint, LocustReport, Scenario } from '../api/locust'

export const reportPath = (id: string) => '/locust/reports/' + id

export const successRate = (r: LocustReport) =>
  r.total.num_requests ? Math.round(10000 * (1 - r.total.num_failures / r.total.num_requests)) / 100 : null

export function scenarioLabel(run: Scenario) {
  return (
    Object.entries(run.tasks_by_class)
      .map(([cls, tasks]) => (tasks.length ? cls + ' / ' + tasks.join(', ') : cls))
      .join(' · ') || 'Сценарий неизвестен'
  )
}

export const fmt = (n: number | null) => (n == null ? '—' : n.toLocaleString('ru-RU', { maximumFractionDigits: 2 }))
export function percent(n: number | null) {
  return n == null ? '—' : n > 0 && n < 0.01 ? '<0,01%' : fmt(n) + '%'
}

// Local day boundaries can have different offsets across a daylight saving transition.
export function dashboardQuery(
  host: string,
  userClass: string,
  task: string,
  endpoint: Endpoint | null,
  from: string,
  to: string,
) {
  const params = new URLSearchParams()
  if (host) params.set('host', host)
  if (userClass) params.set('user_class', userClass)
  if (task) params.set('task', task)
  if (endpoint) {
    params.set('method', endpoint.method)
    params.set('endpoint', endpoint.name)
  }
  if (from) params.set('start_from', new Date(from + 'T00:00:00').toISOString())
  if (to) {
    const end = new Date(to + 'T00:00:00')
    end.setDate(end.getDate() + 1)
    params.set('start_before', end.toISOString())
  }
  return params
}

function signedChange(value: number | null, unit: string) {
  if (value == null) return '—'
  const sign = value > 0 ? '+' : value < 0 ? '−' : ''
  const magnitude = value && Math.abs(value) < 0.01 ? '<0,01' : fmt(Math.abs(value))
  return sign + magnitude + unit
}

export function comparisonRow(
  label: string,
  a: number | null,
  b: number | null,
  kind: 'volume' | 'rate' | 'latency' | 'errors',
) {
  const format = kind === 'rate' ? percent : fmt
  const delta = a == null || b == null ? null : b - a
  return {
    label,
    a: format(a),
    b: format(b),
    change: signedChange(delta, kind === 'rate' ? ' п. п.' : ''),
    relative: signedChange(delta == null || a == null || a === 0 ? null : (delta / a) * 100, '%'),
    color: kind === 'volume' || !delta ? '' : delta > 0 ? 'worse' : 'better',
  }
}
