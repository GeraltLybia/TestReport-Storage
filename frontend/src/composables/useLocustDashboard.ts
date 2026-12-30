import { computed, ref, watch } from 'vue'
import { loadLocustDashboard, type Endpoint, type LocustAnalytics } from '../api/locust'
import { dashboardQuery } from '../utils/locust'

export function useLocustDashboard() {
  const data = ref<LocustAnalytics>()
  const loading = ref(false)
  const error = ref('')
  const host = ref('')
  const userClass = ref('')
  const task = ref('')
  const endpoint = ref<Endpoint | null>(null)
  const from = ref('')
  const to = ref('')
  watch(userClass, () => {
    task.value = ''
  })
  const revision = ref(0)
  function reset() {
    endpoint.value = null
    host.value = userClass.value = task.value = from.value = to.value = ''
  }

  watch(
    [host, userClass, task, endpoint, from, to, revision],
    async (_, __, onCleanup) => {
      const controller = new AbortController()
      onCleanup(() => controller.abort())
      loading.value = true
      error.value = ''
      try {
        const params = dashboardQuery(host.value, userClass.value, task.value, endpoint.value, from.value, to.value)
        const result = await loadLocustDashboard(params, controller.signal)
        if (!controller.signal.aborted) data.value = result
      } catch (e) {
        if (!controller.signal.aborted) error.value = e instanceof Error ? e.message : String(e)
      } finally {
        if (!controller.signal.aborted) loading.value = false
      }
    },
    { immediate: true },
  )

  const runs = computed(() => data.value?.runs ?? [])
  const pair = ref({ A: '', B: '' })
  watch([runs, endpoint], ([list, selectedEndpoint]) => {
    if (!selectedEndpoint || list.length < 2) {
      pair.value = { A: '', B: '' }
      return
    }
    const a = list.find((r) => r.id === pair.value.A)
    const b = list.find((r) => r.id === pair.value.B) ?? list.find((r) => r !== a)!
    pair.value = { A: (a ?? list.find((r) => r !== b)!).id, B: b.id }
  })

  function refresh() {
    revision.value++
  }

  return { data, runs, loading, error, host, userClass, task, endpoint, from, to, reset, refresh, pair }
}
