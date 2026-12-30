<script setup lang="ts">
import PButton from 'primevue/button'
import { computed, ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ReportUpload from '../../components/common/layout/ReportUpload.vue'
import { deleteLocust, listLocust, uploadLocust, type LocustReport } from '../../api/locust'
import LocustReportsSidebar from '../../components/common/locust/LocustReportsSidebar.vue'
import LocustReportViewer from '../../components/common/locust/LocustReportViewer.vue'
import { reportPath } from '../../utils/locust'

const route = useRoute()
const router = useRouter()
const reports = ref<LocustReport[]>([])
const query = ref('')
const filter = ref('Все')
const collapsed = ref(false)
const busy = ref(false)
const error = ref('')
const active = computed(() => reports.value.find((r) => r.id === route.params.reportId) ?? reports.value[0])

watch([active, () => route.params.reportId], ([report, id]) => {
  if (route.name !== 'locust-reports') return
  if (!busy.value && report && report.id !== id) router.replace(reportPath(report.id))
  else if (!report && id && !busy.value && !error.value) router.replace('/locust/reports')
})

async function refresh(action?: () => Promise<string | void>) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const id = await action?.()
    const items = await listLocust()
    if (route.name !== 'locust-reports') return
    if (id) {
      query.value = ''
      filter.value = 'Все'
      await router.replace(reportPath(id))
    }
    reports.value = items
    if (items.length && active.value && route.params.reportId !== active.value.id)
      await router.replace(reportPath(active.value.id))
    if (!items.length && route.params.reportId) await router.replace('/locust/reports')
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    busy.value = false
  }
}
onMounted(() => refresh())

function upload(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  input.value = ''
  refresh(async () => (await uploadLocust(file)).id)
}

function remove(id: string) {
  refresh(async () => {
    await deleteLocust(id)
  })
}
</script>

<template>
  <div class="reports-view">
    <ReportUpload format="Locust" :uploading="busy" @upload="upload" />
    <header class="reports-head">
      <h1>Отчёты Locust</h1>
      <p>В хранилище · {{ reports.length }}</p>
    </header>
    <div v-if="error" class="reports-view-error" role="alert">
      <p>{{ error }}</p>
      <PButton text size="small" @click="refresh()">Повторить</PButton>
    </div>
    <main class="reports-view-main" :class="{ 'reports-view-main--collapsed': collapsed }">
      <LocustReportsSidebar
        v-model:collapsed="collapsed"
        v-model:query="query"
        v-model:filter="filter"
        :reports="reports"
        :active-id="active?.id"
        :busy="busy"
        @refresh="refresh()"
      />
      <LocustReportViewer :active="active" :busy="busy" @remove="remove" />
    </main>
  </div>
</template>

<style scoped src="../../assets/style/views/reports/ReportsView.css"></style>
