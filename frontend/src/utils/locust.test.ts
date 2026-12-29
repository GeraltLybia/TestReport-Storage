import { expect, it } from 'vitest'
import { comparisonRow, dashboardQuery, percent } from './locust'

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

it('compares B against A and keeps missing values distinct from zero', () => {
  expect(comparisonRow('P95', 110, 780, 'latency')).toMatchObject({ change: '+670', color: 'worse' })
  expect(comparisonRow('P95', 780, 110, 'latency')).toMatchObject({ change: '−670', color: 'better' })
  expect(comparisonRow('P95', null, 0, 'latency')).toMatchObject({ a: '—', b: '0', change: '—', color: '' })
  expect(comparisonRow('RPS', 20, 100, 'volume')).toMatchObject({ change: '+80', color: '' })
  expect(comparisonRow('Ошибки', 0, 5, 'rate')).toMatchObject({ change: '+5 п. п.', b: '5%' })
})

it('uses A as the denominator for percentage changes', () => {
  expect(comparisonRow('P95', 110, 780, 'latency').relative).toBe('+609,09%')
  expect(comparisonRow('P95', 780, 110, 'latency').relative).toBe('−85,9%')
  expect(comparisonRow('P95', 110, 110, 'latency').relative).toBe('0%')
  expect(comparisonRow('P95', 110, 0, 'latency').relative).toBe('−100%')
  expect(comparisonRow('P95', 0, 110, 'latency').relative).toBe('—')
  expect(comparisonRow('P95', 110, null, 'latency').relative).toBe('—')
  expect(comparisonRow('Ошибки', 2, 3, 'rate')).toMatchObject({ change: '+1 п. п.', relative: '+50%' })
})
