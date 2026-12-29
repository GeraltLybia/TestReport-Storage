<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { loadLocustDashboard, type Endpoint, type LocustAnalytics, type LocustRun } from '../../api/locust'
import { formatDate, formatDuration } from '../../utils/reports'
import { dashboardQuery, fmt, percent, scenarioLabel } from '../../utils/locust'

const data = ref<LocustAnalytics>()
const loading = ref(false)
const error = ref('')
const host = ref('')
const userClass = ref('')
const task = ref('')
const endpoint = ref<Endpoint | null>(null)
const metric = ref(0)
watch(userClass, () => {
  task.value = ''
})
watch(endpoint, () => {
  if (metric.value === 4) metric.value = 0
})
const endpoints = computed(() => {
  const list = data.value?.endpoints ?? []
  const current = endpoint.value
  return current && !list.some((e) => e.method === current.method && e.name === current.name)
    ? [current, ...list]
    : list
})
const from = ref('')
const to = ref('')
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
const metrics = computed(() => {
  if (!data.value) return []
  const { total, failed_runs, peak_rps, peak_users } = data.value
  return [
    ['Прогоны', fmt(runs.value.length), 'С ошибками · ' + fmt(failed_runs)],
    ['Запросы', fmt(total.num_requests), 'Ошибки · ' + fmt(total.num_failures)],
    ['Доля ошибок', percent(total.rate), 'От всех запросов'],
    ['Среднее время', fmt(total.avg), 'мс на запрос'],
    endpoint.value
      ? ['Лучший средний RPS', fmt(data.value.max_run_rps), 'Максимум по прогонам']
      : ['Пиковый RPS', fmt(peak_rps), 'Пик пользователей · ' + fmt(peak_users)],
  ]
})
const options = computed(() =>
  [
    { label: 'Средний RPS', value: (r: LocustRun) => r.total_rps },
    { label: 'P95, мс', value: (r: LocustRun) => r.p95 },
    { label: 'P99, мс', value: (r: LocustRun) => r.p99 },
    { label: 'Ошибки, %', value: (r: LocustRun) => r.rate },
    { label: 'Пик пользователей', value: (r: LocustRun) => r.peak_users },
  ].slice(0, endpoint.value ? 4 : 5),
)
const chart = computed(() => {
  const series = options.value[metric.value]!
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
          <p>История прогонов стенда · выбрано {{ runs.length }} из {{ data?.indexed ?? 0 }}</p>
        </div>
        <div class="actions">
          <button class="filter-reset" :disabled="loading" @click="revision++">Обновить</button
          ><RouterLink to="/locust/reports">Отчёты ↗</RouterLink>
        </div>
      </header>
      <section v-if="data?.indexed" class="dashboard-filters">
        <div class="filters-grid">
          <label class="filter-field"
            >Хост<span class="select-wrap"
              ><select v-model="host">
                <option value="">Все хосты</option>
                <option v-for="h in data.hosts" :key="h">{{ h }}</option>
              </select></span
            ></label
          >
          <label class="filter-field"
            >Класс<span class="select-wrap"
              ><select v-model="userClass">
                <option value="">Все классы</option>
                <option v-for="name in data.classes" :key="name">{{ name }}</option>
              </select></span
            ></label
          >
          <label class="filter-field"
            >Задача<span class="select-wrap"
              ><select v-model="task">
                <option value="">Все задачи</option>
                <option v-for="name in data.tasks" :key="name">{{ name }}</option>
              </select></span
            ></label
          >
          <label class="filter-field endpoint"
            >Эндпоинт<span class="select-wrap"
              ><select v-model="endpoint" :title="endpoint ? endpoint.method + ' ' + endpoint.name : 'Все эндпоинты'">
                <option :value="null">Все эндпоинты</option>
                <option v-for="(item, i) in endpoints" :key="i" :value="item">{{ item.method }} {{ item.name }}</option>
              </select></span
            ></label
          >
          <label class="filter-field"
            >Начало периода<input v-model="from" class="date-range" type="date" :max="to"
          /></label>
          <label class="filter-field"
            >Конец периода<input v-model="to" class="date-range" type="date" :min="from"
          /></label>
          <button v-if="host || userClass || task || endpoint || from || to" class="filter-reset" @click="reset">
            Сбросить фильтры
          </button>
        </div>
        <span v-if="task || userClass" class="kpi-note"
          >Класс и задача отбирают целые прогоны. В HTML нет связи между задачей и запросом. Для метрик одной операции
          выберите эндпоинт.</span
        >
      </section>
      <p v-if="error" class="dashboard-state dashboard-state--error" role="alert">{{ error }}</p>
      <p v-else-if="loading" class="dashboard-state">Загрузка истории…</p>
      <p v-else-if="!data || !runs.length" class="dashboard-state">
        {{
          data?.indexed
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
          <strong v-if="endpoint" class="target">{{ endpoint.method }} {{ endpoint.name }}</strong>
          <div class="chart">
            <component
              :is="point.run.has_html ? 'a' : 'div'"
              v-for="point in chart"
              :key="point.run.id"
              class="column"
              :href="point.run.has_html ? reportPath(point.run) : undefined"
              :title="
                [point.run.host, scenarioLabel(point.run), formatDate(point.run.start_time), point.label].join(' · ')
              "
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
                <tr v-for="(g, i) in data.operations" :key="i">
                  <td>
                    <button
                      type="button"
                      class="operation"
                      title="Показать динамику эндпоинта"
                      @click="endpoint = { method: g.method, name: g.name }"
                    >
                      {{ g.method }} {{ g.name }}</button
                    ><small>{{ g.host || 'Не указан' }} · {{ scenarioLabel(g) }}</small>
                  </td>
                  <td>{{ g.count }}</td>
                  <td>{{ fmt(g.num_requests) }}</td>
                  <td>{{ fmt(g.num_failures) }}</td>
                  <td>{{ percent(g.rate) }}</td>
                  <td>{{ fmt(g.avg) }}</td>
                  <td>{{ fmt(g.p95) }}</td>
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
        <section v-if="data.issues.length" class="panel">
          <h2 class="panel-title">{{ endpoint ? 'Ошибки эндпоинта' : 'Ошибки и исключения по частоте' }}</h2>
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
                <tr v-for="p in data.issues" :key="p.message">
                  <td class="message">{{ p.message }}</td>
                  <td>{{ p.runs }} / {{ runs.length }}</td>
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
                    {{ r.host || 'Не указан' }}<small>{{ scenarioLabel(r) }}</small>
                  </td>
                  <td>{{ formatDuration(Date.parse(r.end_time) - Date.parse(r.start_time)) }}</td>
                  <td>{{ fmt(r.num_requests) }}</td>
                  <td>{{ percent(r.rate) }}</td>
                  <td>{{ fmt(r.total_rps) }}</td>
                  <td>{{ fmt(r.p95) }}</td>
                  <td>{{ fmt(r.p99) }}</td>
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
.target {
  overflow-wrap: anywhere;
  color: var(--accent-strong);
  font: 0.92rem var(--font-mono);
}
.operation {
  background: none;
  border: none;
  padding: 0;
  cursor: pointer;
  font: inherit;
  color: var(--accent-strong);
}
.operation:hover {
  text-decoration: underline;
}
@media (min-width: 760px) {
  .filters-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .endpoint {
    grid-column: span 2;
  }
}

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
