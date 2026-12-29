import type { LocustRun, Stats } from '../api/locust'

export const fmt = (n: number | null) => (n == null ? '—' : n.toLocaleString('ru-RU', { maximumFractionDigits: 2 }))
export const errorRate = (s: Pick<Stats, 'num_requests' | 'num_failures'>) =>
  s.num_requests ? (100 * s.num_failures) / s.num_requests : null
export function percent(n: number | null) {
  return n == null ? '—' : n > 0 && n < 0.01 ? '<0,01%' : fmt(n) + '%'
}
export function summarize(rows: Stats[]) {
  let num_requests = 0,
    num_failures = 0,
    timed = 0,
    elapsed = 0
  for (const s of rows) {
    num_requests += s.num_requests
    num_failures += s.num_failures
    if (s.avg_response_time !== null) {
      timed += s.num_requests
      elapsed += s.num_requests * s.avg_response_time
    }
  }
  return {
    num_requests,
    num_failures,
    avg: timed ? elapsed / timed : null,
    rate: errorRate({ num_requests, num_failures }),
  }
}

export function operations(runs: LocustRun[]) {
  const groups = new Map<string, { run: LocustRun; stats: Stats }[]>()
  for (const run of runs) {
    for (const stats of run.requests) {
      const key = JSON.stringify([run.host, run.locustfile, stats.method, stats.name])
      const group = groups.get(key) ?? []
      group.push({ run, stats })
      groups.set(key, group)
    }
  }
  return [...groups.entries()]
    .map(([key, items]) => {
      items.sort((a, b) => Date.parse(b.run.start_time) - Date.parse(a.run.start_time))
      const { run, stats } = items[0]!
      const prev = items[1]?.stats.p95
      const delta = prev != null && stats.p95 != null ? stats.p95 - prev : null
      return { key, run, stats, delta, count: items.length, ...summarize(items.map((i) => i.stats)) }
    })
    .sort((a, b) => b.num_failures - a.num_failures || b.num_requests - a.num_requests)
}

export function issues(runs: LocustRun[]) {
  const groups = new Map<string, { message: string; count: number; ids: Set<string> }>()
  function add(id: string, message: string, count: number) {
    const group = groups.get(message) ?? { message, count: 0, ids: new Set<string>() }
    group.ids.add(id)
    group.count += count
    groups.set(message, group)
  }
  for (const r of runs) {
    for (const f of r.failures) add(r.id, f.method + ' ' + f.name + ' · ' + f.error, f.occurrences)
    for (const e of r.exceptions) add(r.id, 'Исключение · ' + e.msg, e.count)
  }
  return [...groups.values()].sort((a, b) => b.ids.size - a.ids.size || b.count - a.count)
}
