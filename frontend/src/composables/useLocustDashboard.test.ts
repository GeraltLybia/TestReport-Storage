import { flushPromises } from '@vue/test-utils'
import { effectScope } from 'vue'
import { afterEach, expect, it, vi } from 'vitest'
import { loadLocustDashboard, type LocustAnalytics } from '../api/locust'
import { useLocustDashboard } from './useLocustDashboard'

vi.mock('../api/locust', () => ({ loadLocustDashboard: vi.fn() }))
const load = vi.mocked(loadLocustDashboard)
const result = (...ids: string[]) => ({ runs: ids.map((id) => ({ id })) }) as LocustAnalytics

function setup() {
  const scope = effectScope()
  const dashboard = scope.run(useLocustDashboard)!
  return { dashboard, scope }
}

afterEach(() => load.mockReset())

it('keeps the selected comparison across refreshes and replaces only a missing run', async () => {
  load.mockResolvedValue(result('new', 'previous', 'old'))
  const { dashboard, scope } = setup()
  await flushPromises()
  expect(dashboard.pair.value).toEqual({ A: '', B: '' })
  dashboard.endpoint.value = { method: 'GET', name: '/orders' }
  await flushPromises()
  expect(dashboard.pair.value).toEqual({ A: 'previous', B: 'new' })

  dashboard.pair.value = { A: 'new', B: 'old' }
  dashboard.refresh()
  await flushPromises()
  expect(dashboard.pair.value).toEqual({ A: 'new', B: 'old' })

  load.mockResolvedValue(result('new', 'previous'))
  dashboard.refresh()
  await flushPromises()
  expect(dashboard.pair.value).toEqual({ A: 'new', B: 'previous' })
  dashboard.reset()
  await flushPromises()
  expect(dashboard.pair.value).toEqual({ A: '', B: '' })
  scope.stop()
})

it('cancels the previous request and clears the task when the class changes', async () => {
  load.mockResolvedValue(result())
  const { dashboard, scope } = setup()
  dashboard.task.value = 'create_order'
  await flushPromises()
  const previous = load.mock.lastCall![1]
  dashboard.userClass.value = 'Customer'
  await flushPromises()
  expect(previous.aborted).toBe(true)
  expect(load.mock.lastCall![0].toString()).toBe('user_class=Customer')
  scope.stop()
})
