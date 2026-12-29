import { expect, it } from 'vitest'
import { dashboardQuery, percent } from './locust'

it('omits empty dashboard filters', () => {
  expect(dashboardQuery('', '', '', null, '', '').toString()).toBe('')
})
it('sends an exclusive next local midnight and encodes the host and scenario', () => {
  const host = 'https://example.test:9000'
  const endpoint = { method: 'POST', name: '/orders?a=1&b=2' }
  const params = new URLSearchParams(
    dashboardQuery(host, 'Buyer', 'invoice_task', endpoint, '2026-03-28', '2026-03-29').toString(),
  )
  expect(params.get('start_from')).toBe(new Date(2026, 2, 28).toISOString())
  expect(params.get('start_before')).toBe(new Date(2026, 2, 30).toISOString())
  expect(params.get('host')).toBe(host)
  expect(params.get('user_class')).toBe('Buyer')
  expect(params.get('task')).toBe('invoice_task')
  expect(params.get('endpoint')).toBe(endpoint.name)
  expect(params.get('method')).toBe(endpoint.method)
  expect(params.has('locustfile')).toBe(false)
})
it('distinguishes missing, zero and small nonzero error rates', () => {
  expect([null, 0, 0.001].map(percent)).toEqual(['—', '0%', '<0,01%'])
})
