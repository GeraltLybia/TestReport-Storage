<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import EntityToolbar, { type ToolbarMenuItem } from '../../components/common/layout/EntityToolbar.vue'
import { deleteLocust, listLocust, locustUrl, uploadLocust, type LocustReport } from '../../api/locust'
import { percent } from '../../utils/locust'
import { formatDate, formatDuration, formatSize } from '../../utils/reports'

const route = useRoute()
const router = useRouter()
const reports = ref<LocustReport[]>([])
const query = ref('')
const filter = ref('Все')
const collapsed = ref(false)
const busy = ref(false)
const error = ref('')
const input = ref<HTMLInputElement>()
const active = computed(() => reports.value.find((r) => r.id === route.params.reportId) ?? reports.value[0])
const filtered = computed(() =>
  reports.value.filter((r) => {
    if (filter.value !== 'Все' && (filter.value === 'С ошибками') !== Boolean(r.total.num_failures)) return false
    return [r.name, r.host, r.id, r.locustfile, formatDate(r.start_time)]
      .join(' ')
      .toLowerCase()
      .includes(query.value.trim().toLowerCase())
  }),
)
const reportPath = (id: string) => '/locust/reports/' + id
const success = (r: LocustReport) =>
  r.total.num_requests ? Math.round(10000 * (1 - r.total.num_failures / r.total.num_requests)) / 100 : null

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

function upload() {
  const file = input.value?.files?.[0]
  if (!file || !input.value) return
  input.value.value = ''
  refresh(async () => (await uploadLocust(file)).id)
}

const menu = computed<ToolbarMenuItem[]>(() => {
  const r = active.value
  if (!r) return []
  return [
    {
      label: 'Скачать HTML',
      icon: 'download',
      action: () => window.location.assign(locustUrl('/' + r.id + '/download')),
    },
    {
      label: 'Удалить отчёт',
      icon: 'delete',
      danger: true,
      action: () => {
        if (confirm('Удалить отчёт «' + r.name + '» и его показатели из истории?'))
          refresh(async () => {
            await deleteLocust(r.id)
          })
      },
    },
  ]
})
</script>
<template>
  <div class="reports-view">
    <header class="reports-head">
      <div>
        <h1>Отчёты Locust</h1>
        <p>В хранилище · {{ reports.length }}</p>
      </div>
      <input ref="input" type="file" accept=".html" hidden @change="upload" />
      <button class="upload" :disabled="busy" @click="input?.click()">Загрузить HTML</button>
    </header>
    <div v-if="error" class="reports-view-error" role="alert">
      <p>{{ error }}</p>
      <button class="text-button" @click="refresh()">Повторить</button>
    </div>
    <main class="reports-view-main" :class="{ 'reports-view-main--collapsed': collapsed }">
      <section class="sidebar" :class="{ 'sidebar--collapsed': collapsed }" aria-label="Список отчётов Locust">
        <div class="sidebar-toolbar">
          <template v-if="!collapsed">
            <label class="sidebar-search"
              ><span class="visually-hidden">Поиск отчётов</span>
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="11" cy="11" r="7" />
                <path d="M20 20l-3.5-3.5" />
              </svg>
              <input v-model="query" type="search" placeholder="Имя, хост, дата или ID"
            /></label>
            <button
              class="icon-button"
              :class="{ 'icon-button--spin': busy }"
              aria-label="Обновить список"
              @click="refresh()"
            >
              <svg viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7" /></svg>
            </button>
          </template>
          <button
            class="icon-button"
            :aria-label="collapsed ? 'Развернуть список отчётов' : 'Свернуть список отчётов'"
            @click="collapsed = !collapsed"
          >
            <svg viewBox="0 0 24 24">
              <path :d="collapsed ? 'm13 6 6 6-6 6M6 6l6 6-6 6' : 'm11 6-6 6 6 6M18 6l-6 6 6 6'" />
            </svg>
          </button>
        </div>
        <div v-if="!collapsed" class="segmented">
          <button
            v-for="item in ['Все', 'С ошибками', 'Без ошибок']"
            :key="item"
            :aria-pressed="filter === item"
            @click="filter = item"
          >
            {{ item }}
          </button>
        </div>
        <p v-if="!collapsed && !filtered.length" class="sidebar-empty">
          {{ busy ? 'Загрузка…' : reports.length ? 'Ничего не найдено' : 'Загрузите первый HTML-отчёт.' }}
        </p>
        <ul :class="collapsed ? 'report-rail' : 'report-list'">
          <li v-for="r in collapsed ? reports : filtered" :key="r.id">
            <RouterLink
              :to="reportPath(r.id)"
              :title="r.name"
              :class="collapsed ? 'report-rail-item' : 'report-item'"
              :aria-current="active?.id === r.id ? 'page' : undefined"
              :active-class="collapsed ? 'report-rail-item--active' : 'report-item--active'"
            >
              <span
                class="report-ring"
                :style="{ '--ring-passed': success(r) ?? 0, '--ring-failed': 100 - (success(r) ?? 100) }"
                ><span>{{ percent(success(r)) }}</span></span
              >
              <span v-if="!collapsed" class="report-main">
                <span class="report-name">{{ r.host || r.locustfile }}</span>
                <span class="report-meta">{{ r.name }}</span>
                <span class="report-meta"
                  >{{ formatDate(r.start_time) }} ·
                  {{ formatDuration(Date.parse(r.end_time) - Date.parse(r.start_time)) }}</span
                >
                <span class="report-meta"
                  >{{ r.total.num_requests.toLocaleString('ru-RU') }} запросов ·
                  {{ r.total.total_rps.toFixed(1) }} RPS</span
                >
              </span>
            </RouterLink>
          </li>
        </ul>
      </section>
      <section class="viewer">
        <template v-if="active">
          <EntityToolbar
            :reset-key="active.id"
            :title="active.name"
            :date-time="formatDate(active.start_time)"
            :user="active.host"
            :tone="active.total.num_failures ? 'failed' : 'passed'"
            :status="active.total.num_failures ? 'С ошибками' : 'Без ошибок'"
            :pass-rate="success(active)"
            :counts="[
              { label: 'запросов', value: active.total.num_requests },
              { label: 'ошибок', value: active.total.num_failures, dot: 'failed' },
            ]"
            :meta="[
              { label: 'Сценарий', value: active.locustfile },
              { label: 'Размер', value: formatSize(active.size) },
              { label: 'Загружен', value: formatDate(active.created_at) },
            ]"
            :link="{ label: 'Открыть отдельно', href: locustUrl('/' + active.id + '/view') }"
            :menu="menu"
          />
          <div class="viewer-frame-wrap">
            <iframe
              :key="active.id"
              class="viewer-frame"
              :title="'Locust · ' + active.name"
              sandbox="allow-scripts"
              :src="locustUrl('/' + active.id + '/view')"
            />
          </div>
        </template>
        <div v-else class="viewer-placeholder viewer-placeholder--empty">
          {{ busy ? 'Загрузка…' : 'Нет отчётов для просмотра' }}
        </div>
      </section>
    </main>
  </div>
</template>
<style scoped src="../../assets/style/views/reports/ReportsView.css"></style>
<style scoped src="../../assets/style/components/reports/ReportsSidebar.css"></style>
<style scoped src="../../assets/style/components/reports/ReportListItem.css"></style>
<style scoped src="../../assets/style/components/reports/ReportViewer.css"></style>
<style scoped>
.reports-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}
.upload {
  border: none;
  border-radius: 10px;
  padding: 0.7rem 1rem;
  background: var(--btn-primary-bg);
  color: var(--btn-primary-text);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}
.upload:disabled {
  opacity: 0.6;
}
.segmented {
  grid-template-columns: 0.6fr 1fr 1fr;
}
.report-ring {
  flex-shrink: 0;
}
a {
  text-decoration: none;
}
@media (max-width: 900px) {
  .report-rail {
    flex-direction: row;
    max-width: 100%;
  }
}
</style>
