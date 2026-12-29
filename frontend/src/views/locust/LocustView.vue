<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  deleteLocust,
  listLocust,
  loadDashboard,
  locustUrl,
  uploadLocust,
  type LocustReport,
  type LocustDashboard,
  type Stats,
} from '../../api/locust'
import { formatDate, formatDuration, formatSize } from '../../utils/reports'

const route = useRoute()
const router = useRouter()
const reports = ref<LocustReport[]>([])
const detail = ref<LocustDashboard>()
const dashboard = computed(() => route.name === 'locust-dashboard')
const active = computed(() =>
  route.params.reportId
    ? reports.value.find((r) => r.id === route.params.reportId)
    : dashboard.value
      ? reports.value[0]
      : undefined,
)
const busy = ref(false)
const error = ref('')
const input = ref<HTMLInputElement>()
const fmt = (n: number | null) => (n == null ? '—' : n.toLocaleString('ru-RU', { maximumFractionDigits: 2 }))
const rate = (s: Stats) => (s.num_requests ? fmt((100 * s.num_failures) / s.num_requests) + '%' : '—')
const duration = (r: LocustReport) => formatDuration(Date.parse(r.end_time) - Date.parse(r.start_time))
const maxRps = computed(() => Math.max(1, ...reports.value.map((r) => r.total.total_rps)))
const metrics = computed(() => {
  const d = detail.value
  if (!d) return []
  const s = d.total
  return [
    ['Запросы', fmt(s.num_requests)],
    ['Ошибки', fmt(s.num_failures) + ' · ' + rate(s)],
    ['Средний RPS', fmt(s.total_rps)],
    ['Пиковый RPS', fmt(d.peak_rps)],
    ['Пик пользователей', fmt(d.peak_users)],
    ['Среднее, мс', fmt(s.avg_response_time)],
    ['P95, мс', fmt(s.p95)],
    ['P99, мс', fmt(s.p99)],
  ]
})

let revision = 0
async function refresh() {
  const version = ++revision
  busy.value = true
  error.value = ''
  detail.value = undefined
  try {
    const list = await listLocust()
    if (version !== revision) return
    reports.value = list.sort((a, b) => Date.parse(b.start_time) - Date.parse(a.start_time))
    if (route.params.reportId && !active.value) error.value = 'Отчёт не найден'
    if (dashboard.value && active.value) {
      const data = await loadDashboard(active.value.id)
      if (version === revision) detail.value = data
    }
  } catch (e) {
    if (version === revision) error.value = String(e)
  } finally {
    if (version === revision) busy.value = false
  }
}
watch(() => route.path, refresh, { immediate: true })

async function change(file?: File, report?: LocustReport) {
  if (report && !confirm('Удалить отчёт «' + report.name + '»?')) return
  if (!report && !file) return
  const version = ++revision
  busy.value = true
  error.value = ''
  try {
    if (report) await deleteLocust(report.id)
    if (file) await uploadLocust(file)
    if (version !== revision) return
    if (route.params.reportId) await router.push('/locust/reports')
    else await refresh()
  } catch (e) {
    if (version === revision) error.value = String(e)
  } finally {
    if (input.value) input.value.value = ''
    if (version === revision) busy.value = false
  }
}
</script>

<template>
  <main>
    <header>
      <div>
        <small>Locust</small>
        <h1>{{ dashboard ? 'Дашборд нагрузки' : 'Отчёты о нагрузке' }}</h1>
      </div>
      <RouterLink v-if="dashboard" class="button" to="/locust/reports">Все отчёты</RouterLink>
      <RouterLink v-else-if="route.params.reportId" class="button" to="/locust/reports">← К списку</RouterLink>
      <template v-else>
        <input ref="input" type="file" accept=".html" hidden @change="change(input?.files?.[0])" />
        <button class="button primary" :disabled="busy" @click="input?.click()">Загрузить HTML</button>
      </template>
    </header>
    <p v-if="error" role="alert">{{ error }} <button @click="refresh">Обновить</button></p>
    <p v-if="busy" role="status">Загрузка…</p>
    <section v-else-if="!reports.length && !error">
      Пока нет прогонов. Загрузите HTML из Locust в разделе <RouterLink to="/locust/reports">«Отчёты»</RouterLink>.
    </section>

    <template v-if="dashboard">
      <section v-if="reports.length">
        <h2>Прогоны стенда</h2>
        <table>
          <thead>
            <tr>
              <th>Начало</th>
              <th>Хост</th>
              <th>Длительность</th>
              <th>Запросы</th>
              <th>Ошибки</th>
              <th>P95, мс</th>
              <th>Средний RPS</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in reports" :key="r.id" :class="{ selected: r.id === active?.id }">
              <td>
                <RouterLink :to="'/locust/dashboard/' + r.id" :title="r.name">{{
                  formatDate(r.start_time)
                }}</RouterLink>
              </td>
              <td>{{ r.host || r.locustfile }}</td>
              <td>{{ duration(r) }}</td>
              <td>{{ fmt(r.total.num_requests) }}</td>
              <td>{{ rate(r.total) }}</td>
              <td>{{ fmt(r.total.p95) }}</td>
              <td>
                <span class="bar" :style="{ width: (65 * r.total.total_rps) / maxRps + 'px' }"></span
                >{{ fmt(r.total.total_rps) }}
              </td>
            </tr>
          </tbody>
        </table>
      </section>
      <template v-if="detail">
        <header>
          <div>
            <h2>{{ detail.host || detail.locustfile }}</h2>
            {{ formatDate(detail.start_time) }} · {{ duration(detail) }} · {{ detail.locustfile }}
          </div>
          <RouterLink class="button" :to="'/locust/reports/' + detail.id">Открыть HTML ↗</RouterLink>
        </header>
        <div class="metrics">
          <section v-for="[label, value] in metrics" :key="label">
            {{ label }}<strong>{{ value }}</strong>
          </section>
        </div>
        <section>
          <h2>Операции</h2>
          <table>
            <thead>
              <tr>
                <th>Запрос</th>
                <th>Всего</th>
                <th>Ошибки</th>
                <th>RPS</th>
                <th>Среднее, мс</th>
                <th>P95, мс</th>
                <th>P99, мс</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(s, i) in detail.requests" :key="i">
                <td>{{ s.method }} {{ s.name }}</td>
                <td>{{ fmt(s.num_requests) }}</td>
                <td>{{ fmt(s.num_failures) }} · {{ rate(s) }}</td>
                <td>{{ fmt(s.total_rps) }}</td>
                <td>{{ fmt(s.avg_response_time) }}</td>
                <td>{{ fmt(s.p95) }}</td>
                <td>{{ fmt(s.p99) }}</td>
              </tr>
            </tbody>
          </table>
        </section>
        <section>
          <h2>Ошибки и исключения</h2>
          <p v-if="!detail.failures.length && !detail.exceptions.length">Нет записей</p>
          <p v-for="(f, i) in detail.failures" :key="'f' + i">
            <b>{{ fmt(f.occurrences) }} ×</b> {{ f.method }} {{ f.name }} — {{ f.error }}
          </p>
          <p v-for="(e, i) in detail.exceptions" :key="i">
            <b>{{ fmt(e.count) }} ×</b> {{ e.msg }}
          </p>
        </section>
      </template>
    </template>
    <template v-else-if="active">
      <header>
        <h2>{{ active.name }}</h2>
        <RouterLink :to="'/locust/dashboard/' + active.id">Дашборд</RouterLink
        ><a :href="locustUrl('/' + active.id + '/download')">Скачать HTML</a>
      </header>
      <iframe title="HTML-отчёт Locust" sandbox="allow-scripts" :src="locustUrl('/' + active.id + '/view')"></iframe>
    </template>
    <template v-else>
      <section v-for="r in reports" :key="r.id">
        <header>
          <div>
            <RouterLink :to="'/locust/reports/' + r.id">{{ r.name }}</RouterLink>
            <p>{{ r.host }} · {{ formatDate(r.start_time) }} · {{ duration(r) }} · {{ formatSize(r.size) }}</p>
          </div>
          <nav>
            <RouterLink :to="'/locust/dashboard/' + r.id">Дашборд</RouterLink
            ><a :href="locustUrl('/' + r.id + '/download')">Скачать</a
            ><button :disabled="busy" @click="change(undefined, r)">Удалить</button>
          </nav>
        </header>
      </section>
    </template>
  </main>
</template>

<style scoped>
main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
  padding: clamp(1rem, 3vw, 2rem);
  color: var(--text-2);
  font-size: 0.9rem;
}
header,
nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
}
header > div {
  flex: 1 1 22rem;
  min-width: 0;
}
header,
p {
  overflow-wrap: anywhere;
}
h1,
h2,
strong {
  margin: 0;
  color: var(--text);
}
h1 {
  font-size: 1.75rem;
}
h2 {
  font-size: 1.05rem;
}
small {
  letter-spacing: 0.1em;
  text-transform: uppercase;
  font-weight: 700;
  color: var(--accent-strong);
}
section,
iframe {
  border: 1px solid var(--border);
  background: var(--surface);
  border-radius: var(--radius-lg);
}
section {
  padding: 1.1rem;
  overflow: auto;
}
p {
  margin: 0.5rem 0 0;
}
a,
button {
  color: var(--accent-strong);
  text-decoration: none;
  font: inherit;
  font-weight: 600;
  cursor: pointer;
  background: none;
  border: none;
  padding: 0;
}
a:hover,
button:hover {
  text-decoration: underline;
}
.button {
  padding: 0.65rem 1rem;
  border: 1px solid var(--accent-border);
  border-radius: var(--radius-sm);
}
.primary {
  background: var(--btn-primary-bg);
  color: var(--btn-primary-text);
}
button:disabled {
  opacity: 0.5;
}
nav button,
[role='alert'],
b {
  color: var(--danger);
}
.metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.75rem;
}
strong {
  display: block;
  font-size: 1.25rem;
  margin-top: 0.35rem;
}
table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
  margin-top: 0.6rem;
  font-size: 0.85rem;
}
td,
th {
  padding: 0.7rem;
  text-align: right;
}
td {
  border-top: 1px solid var(--border);
}
th {
  font-weight: 500;
  color: var(--text-3);
}
td:first-child,
th:first-child {
  text-align: left;
}
.selected {
  background: var(--accent-soft);
  color: var(--text);
}
.bar {
  display: inline-block;
  height: 0.5rem;
  background: var(--accent);
  border-radius: 4px;
  margin-right: 0.5rem;
}
iframe {
  width: 100%;
  height: 78vh;
}
@media (max-width: 1100px) {
  .metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 500px) {
  .metrics {
    grid-template-columns: 1fr;
  }
}
</style>
