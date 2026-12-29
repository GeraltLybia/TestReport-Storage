import type { Endpoint, Scenario } from '../api/locust'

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
