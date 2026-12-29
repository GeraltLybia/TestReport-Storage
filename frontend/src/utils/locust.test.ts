import { expect, it } from 'vitest'
import type { LocustRun, Stats } from '../api/locust'
import { summarize, operations, issues } from './locust'

const stats: Stats = {
  name: '/test',
  method: 'GET',
  num_requests: 10,
  num_failures: 2,
  avg_response_time: 100,
  p95: 120,
  p99: 150,
  total_rps: 3,
}
function run(id: string, host: string, p95: number): LocustRun {
  return {
    id,
    host,
    locustfile: 'test.py',
    name: 'test.html',
    size: 1,
    created_at: '',
    start_time: '2026-01-0' + id,
    end_time: '',
    peak_users: null,
    peak_rps: null,
    total: stats,
    requests: [{ ...stats, p95 }],
    failures: [],
    exceptions: [{ msg: 'timeout', count: 4 }],
    has_html: false,
  }
}
it('weights time and error rate by requests and handles empty data', () => {
  expect(summarize([stats, { ...stats, num_requests: 90, num_failures: 0, avg_response_time: 10 }])).toMatchObject({
    avg: 19,
    rate: 2,
    num_requests: 100,
  })
  expect(summarize([])).toMatchObject({ avg: null, rate: null })
})
it('compares matching operations chronologically, including archived runs', () => {
  const rows = operations([run('1', 'a', 60), run('3', 'b', 40), run('2', 'a', 80)])
  expect(rows.map((r) => [r.count, r.delta])).toEqual([
    [2, 20],
    [1, null],
  ])
})
it('counts distinct runs and total occurrences separately', () => {
  const a = run('1', 'a', 40)
  a.exceptions.push({ msg: 'timeout', count: 2 })
  const result = issues([a, run('2', 'b', 60)])
  expect(result[0]?.ids.size).toBe(2)
  expect(result[0]?.count).toBe(10)
})
