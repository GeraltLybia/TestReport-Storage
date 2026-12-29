import { expect, it } from 'vitest'
import { dashboardQuery, percent } from './locust'

it('omits empty dashboard filters', () => {
  expect(dashboardQuery('', '', '', '').toString()).toBe('')
})
it('sends an exclusive next local midnight and encodes the host and scenario', () => {
  const host = 'https://example.test:9000'
  const file = 'test & load.py'
  const params = new URLSearchParams(dashboardQuery(host, file, '2026-03-28', '2026-03-29').toString())
  expect(params.get('start_from')).toBe(new Date(2026, 2, 28).toISOString())
  expect(params.get('start_before')).toBe(new Date(2026, 2, 30).toISOString())
  expect(params.get('host')).toBe(host)
  expect(params.get('locustfile')).toBe(file)
})
it('distinguishes missing, zero and small nonzero error rates', () => {
  expect([null, 0, 0.001].map(percent)).toEqual(['—', '0%', '<0,01%'])
})
