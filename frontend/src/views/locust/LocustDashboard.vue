<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { loadLocustHistory, type LocustRun } from '../../api/locust'
import { formatDate, formatDuration } from '../../utils/reports'
import { errorRate, fmt, issues, operations, percent, summarize } from '../../utils/locust'

const history = ref<LocustRun[]>([])
const loading = ref(false)
const error = ref('')
const host = ref('')
const file = ref('')
const from = ref('')
const to = ref('')
const allHosts = computed(() => [...new Set(history.value.map((r) => r.host || 'Не указан'))])
const files = computed(() => [...new Set(history.value.map((r) => r.locustfile))])
function reset() {
  host.value = file.value = from.value = to.value = ''
}
async function refresh() {
  loading.value = true
  error.value = ''
  try {
    history.value = await loadLocustHistory()
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
}
onMounted(refresh)
const runs = computed(() =>
  history.value.filter((r) => {
    const date = new Date(r.start_time)
    const day = [
      date.getFullYear(),
      String(date.getMonth() + 1).padStart(2, '0'),
      String(date.getDate()).padStart(2, '0'),
    ].join('-')
    return (
      (!host.value || (r.host || 'Не указан') === host.value) &&
      (!file.value || file.value === r.locustfile) &&
      (!from.value || day >= from.value) &&
      (!to.value || day <= to.value)
    )
  }),
)
const groups = computed(() => operations(runs.value))
const problems = computed(() => issues(runs.value))
const metrics = computed(() => {
  const rows = runs.value
  const total = summarize(rows.map((r) => r.total))
  const peaks = rows.flatMap((r) => (r.peak_rps == null ? [] : [r.peak_rps]))
  const users = rows.flatMap((r) => (r.peak_users == null ? [] : [r.peak_users]))
  return [
    ['Прогоны', fmt(rows.length), 'С ошибками · ' + rows.filter((r) => r.total.num_failures).length],
    ['Запросы', fmt(total.num_requests), 'Ошибки · ' + fmt(total.num_failures)],
    ['Доля ошибок', percent(total.rate), 'От всех запросов'],
    ['Среднее время', fmt(total.avg), 'мс на запрос'],
    [
      'Пиковый RPS',
      peaks.length ? fmt(Math.max(...peaks)) : '—',
      'Пик пользователей · ' + (users.length ? fmt(Math.max(...users)) : '—'),
    ],
  ]
})
const options = [
  { label: 'Средний RPS', value: (r: LocustRun) => r.total.total_rps },
  { label: 'P95, мс', value: (r: LocustRun) => r.total.p95 },
  { label: 'P99, мс', value: (r: LocustRun) => r.total.p99 },
  { label: 'Ошибки, %', value: (r: LocustRun) => errorRate(r.total) },
  { label: 'Пик пользователей', value: (r: LocustRun) => r.peak_users },
]
const metric = ref(0)
const chart = computed(() => {
  const series = options[metric.value]!
  const points = runs.value
    .slice()
    .reverse()
    .map((run) => ({ run, value: series.value(run) }))
  const max = Math.max(0, ...points.map((p) => p.value ?? 0))
  return points.map(({ run, value }) => ({
    run,
    label: metric.value === 3 ? percent(value) : fmt(value),
    height: max && value ? (100 * value) / max : 0,
    missing: value == null,
  }))
})
const reportPath = (r: LocustRun) => '/locust/reports/' + r.id
</script>
<template>
  <main class="dashboard-view">
    <div class="dashboard">
      <header class="dashboard-head">
        <div class="dashboard-copy">
          <span class="dashboard-eyebrow">Locust</span>
          <h1>Нагрузка и производительность</h1>
          <p>История прогонов стенда · выбрано {{ runs.length }} из {{ history.length }}</p>
        </div>
        <div class="actions">
          <button class="filter-reset" :disabled="loading" @click="refresh">Обновить</button
          ><RouterLink to="/locust/reports">Отчёты ↗</RouterLink>
        </div>
      </header>
      <section v-if="history.length" class="dashboard-filters">
        <div class="filters-grid">
          <label class="filter-field"
            >Хост<span class="select-wrap"
              ><select v-model="host">
                <option value="">Все хосты</option>
                <option v-for="h in allHosts" :key="h">{{ h }}</option>
              </select></span
            ></label
          >
          <label class="filter-field"
            >Сценарий<span class="select-wrap"
              ><select v-model="file">
                <option value="">Все сценарии</option>
                <option v-for="f in files" :key="f">{{ f }}</option>
              </select></span
            ></label
          >
          <label class="filter-field"
            >Начало периода<input v-model="from" class="date-range" type="date" :max="to"
          /></label>
          <label class="filter-field"
            >Конец периода<input v-model="to" class="date-range" type="date" :min="from"
          /></label>
          <button v-if="host || file || from || to" class="filter-reset" @click="reset">Сбросить фильтры</button>
        </div>
      </section>
      <p v-if="error" class="dashboard-state dashboard-state--error" role="alert">{{ error }}</p>
      <p v-else-if="loading" class="dashboard-state">Загрузка истории…</p>
      <p v-else-if="!runs.length" class="dashboard-state">
        {{
          history.length
            ? 'За выбранный период с этими фильтрами нет прогонов.'
            : 'Загрузите первый HTML в разделе «Отчёты».'
        }}
      </p>
      <template v-else>
        <div class="kpi-grid">
          <section v-for="[label, value, note] in metrics" :key="label" class="kpi">
            <span class="kpi-label">{{ label }}</span
            ><strong class="kpi-value">{{ value }}</strong
            ><span class="kpi-note">{{ note }}</span>
          </section>
        </div>
        <section class="panel">
          <header class="panel-header">
            <h2 class="panel-title">Динамика по прогонам</h2>
            <div class="switch" role="group" aria-label="Показатель графика">
              <button
                v-for="(option, i) in options"
                :key="option.label"
                :aria-pressed="metric === i"
                @click="metric = i"
              >
                {{ option.label }}
              </button>
            </div>
          </header>
          <div class="chart">
            <component
              :is="point.run.has_html ? 'a' : 'div'"
              v-for="point in chart"
              :key="point.run.id"
              class="column"
              :href="point.run.has_html ? reportPath(point.run) : undefined"
              :title="[point.run.host, point.run.locustfile, formatDate(point.run.start_time), point.label].join(' · ')"
            >
              <div class="plot">
                <div class="bar" :class="{ missing: point.missing }" :style="{ height: point.height + '%' }">
                  <strong>{{ point.label }}</strong>
                </div>
              </div>
              <span>{{ formatDate(point.run.start_time) }}</span>
            </component>
          </div>
        </section>
        <section class="panel">
          <h2 class="panel-title">Операции по хостам и сценариям</h2>
          <div class="scroll">
            <table>
              <thead>
                <tr>
                  <th>Операция</th>
                  <th>Прогоны</th>
                  <th>Запросы</th>
                  <th>Ошибки</th>
                  <th>Доля ошибок</th>
                  <th>Среднее, мс</th>
                  <th>Последний P95, мс</th>
                  <th>Δ P95, мс</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="g in groups" :key="g.key">
                  <td>
                    {{ g.stats.method }} {{ g.stats.name
                    }}<small>{{ g.run.host || 'Не указан' }} · {{ g.run.locustfile }}</small>
                  </td>
                  <td>{{ g.count }}</td>
                  <td>{{ fmt(g.num_requests) }}</td>
                  <td>{{ fmt(g.num_failures) }}</td>
                  <td>{{ percent(g.rate) }}</td>
                  <td>{{ fmt(g.avg) }}</td>
                  <td>{{ fmt(g.stats.p95) }}</td>
                  <td :class="g.delta == null || g.delta === 0 ? '' : g.delta > 0 ? 'worse' : 'better'">
                    {{ g.delta !== null && g.delta > 0 ? '+' : '' }}{{ fmt(g.delta) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <span class="kpi-note"
            >Δ P95 показывает изменение относительно предыдущего запуска той же операции в выборке. Прочерк означает,
            что данных для сравнения нет.</span
          >
        </section>
        <section v-if="problems.length" class="panel">
          <h2 class="panel-title">Ошибки и исключения по частоте</h2>
          <div class="scroll">
            <table>
              <thead>
                <tr>
                  <th>Причина</th>
                  <th>Прогоны</th>
                  <th>Повторения</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="p in problems" :key="p.message">
                  <td class="message">{{ p.message }}</td>
                  <td>{{ p.ids.size }} / {{ runs.length }}</td>
                  <td>{{ fmt(p.count) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
        <section class="panel">
          <h2 class="panel-title">Сравнение прогонов</h2>
          <div class="scroll">
            <table>
              <thead>
                <tr>
                  <th>Начало</th>
                  <th>Хост</th>
                  <th>Длительность</th>
                  <th>Запросы</th>
                  <th>Ошибки</th>
                  <th>Средний RPS</th>
                  <th>P95, мс</th>
                  <th>P99, мс</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in runs" :key="r.id">
                  <td>
                    <RouterLink v-if="r.has_html" :to="reportPath(r)" :title="r.name"
                      >{{ formatDate(r.start_time) }} ↗</RouterLink
                    ><template v-else>{{ formatDate(r.start_time) }}<small>HTML удалён</small></template>
                  </td>
                  <td>
                    {{ r.host || 'Не указан' }}<small>{{ r.locustfile }}</small>
                  </td>
                  <td>{{ formatDuration(Date.parse(r.end_time) - Date.parse(r.start_time)) }}</td>
                  <td>{{ fmt(r.total.num_requests) }}</td>
                  <td>{{ percent(errorRate(r.total)) }}</td>
                  <td>{{ fmt(r.total.total_rps) }}</td>
                  <td>{{ fmt(r.total.p95) }}</td>
                  <td>{{ fmt(r.total.p99) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
    </div>
  </main>
</template>
<style scoped src="../../assets/style/views/reports/DashboardView.css"></style>
<style scoped src="../../assets/style/components/reports/ReportsDashboard.css"></style>
<style scoped>
a {
  color: var(--accent-strong);
  text-decoration: none;
  font-weight: 600;
}
a:hover {
  text-decoration: underline;
}
.actions,
.switch {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-wrap: wrap;
  font-size: 0.85rem;
}
.switch button {
  border: 0;
  background: var(--surface-2);
  color: var(--text-2);
  border-radius: 8px;
  font: inherit;
  cursor: pointer;
  padding: 0.48rem 0.7rem;
}
.switch button[aria-pressed='true'] {
  background: var(--accent-soft);
  color: var(--accent-strong);
  box-shadow: inset 0 0 0 1px var(--accent-border);
}
input.date-range {
  padding: 0 0.7rem;
  display: block;
}
.chart {
  display: flex;
  overflow-x: auto;
  background: repeating-linear-gradient(to top, transparent 0 39px, var(--border) 39px 40px) 0 0/100% 160px no-repeat;
}
.column {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1 0 9rem;
  font: 0.76rem var(--font-mono);
  color: var(--text-2);
  gap: 0.6rem;
  padding: 0 0.4rem 0.5rem;
}
.column:hover {
  background: var(--accent-soft);
}
.plot {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  height: 160px;
  padding-top: 30px;
  width: 100%;
}
.bar {
  position: relative;
  background: var(--accent);
  width: 70%;
  max-width: 7rem;
  border-radius: 6px 6px 0 0;
  min-height: 2px;
}
.bar.missing {
  background: transparent;
}
.bar strong {
  position: absolute;
  bottom: calc(100% + 6px);
  left: 50%;
  transform: translateX(-50%);
  white-space: nowrap;
  color: var(--text);
  font-size: 0.87rem;
}
.scroll {
  overflow: auto;
  max-height: 26rem;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.84rem;
  white-space: nowrap;
}
td,
th {
  text-align: right;
  padding: 0.72rem 0.6rem;
}
th {
  position: sticky;
  top: 0;
  background: var(--surface);
  font-weight: 500;
  color: var(--text-3);
}
td {
  border-top: 1px solid var(--border);
}
td:first-child,
th:first-child {
  text-align: left;
}
small {
  display: block;
  color: var(--text-3);
  margin-top: 0.25rem;
  font-size: 0.76rem;
}
.message {
  white-space: normal;
  overflow-wrap: anywhere;
  min-width: 14rem;
}
.worse {
  color: var(--danger);
}
.better {
  color: var(--success);
}
</style>
