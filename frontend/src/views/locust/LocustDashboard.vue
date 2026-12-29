<script setup lang="ts">
import PButton from 'primevue/button'
import DateField from '../../components/common/layout/DateField.vue'
import SelectButton from 'primevue/selectbutton'
import Select from 'primevue/select'
import { computed, ref, watch } from 'vue'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import { loadLocustDashboard, type Endpoint, type LocustAnalytics, type LocustRun } from '../../api/locust'
import { formatDate, formatDuration } from '../../utils/reports'
import { comparisonRow, dashboardQuery, fmt, percent, scenarioLabel } from '../../utils/locust'

const data = ref<LocustAnalytics>()
const loading = ref(false)
const error = ref('')
const host = ref('')
const userClass = ref('')
const task = ref('')
const endpoint = ref<Endpoint | null>(null)
const metric = ref(0)
const p95Order = ref(-1)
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
const pair = ref({ A: '', B: '' })
watch(runs, (list) => {
  if (!endpoint.value || list.length < 2) {
    pair.value = { A: '', B: '' }
    return
  }
  const a = list.find((r) => r.id === pair.value.A)
  const b = list.find((r) => r.id === pair.value.B) ?? list.find((r) => r !== a)!
  pair.value = { A: (a ?? list.find((r) => r !== b)!).id, B: b.id }
})
const base = computed(() => runs.value.find((r) => r.id === pair.value.A))
const compared = computed(() => runs.value.find((r) => r.id === pair.value.B))
function swapRuns() {
  pair.value = { A: pair.value.B, B: pair.value.A }
}
const comparison = computed(() => {
  const a = base.value
  const b = compared.value
  if (!a || !b) return []
  return [
    comparisonRow('Запросы', a.num_requests, b.num_requests, 'volume'),
    comparisonRow('Средний RPS', a.total_rps, b.total_rps, 'volume'),
    comparisonRow('Ошибки', a.num_failures, b.num_failures, 'errors'),
    comparisonRow('Доля ошибок', a.rate, b.rate, 'rate'),
    comparisonRow('Среднее, мс', a.avg_response_time, b.avg_response_time, 'latency'),
    comparisonRow('P95, мс', a.p95, b.p95, 'latency'),
    comparisonRow('P99, мс', a.p99, b.p99, 'latency'),
  ]
})
const runOptions = computed(() =>
  runs.value.map((r) => ({
    id: r.id,
    label: formatDate(r.start_time) + ' · ' + r.name + ' · ' + r.id.slice(-8),
  })),
)
const endpointOptions = computed(() =>
  endpoints.value.map((value) => ({
    value,
    label: value.method + ' ' + value.name,
  })),
)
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
  ]
    .slice(0, endpoint.value ? 4 : 5)
    .map((option, index) => ({ ...option, index })),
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
          <PButton severity="secondary" class="filter-reset" :disabled="loading" @click="revision++">Обновить</PButton
          ><RouterLink to="/locust/reports">Отчёты ↗</RouterLink>
        </div>
      </header>
      <section v-if="data?.indexed" class="dashboard-filters">
        <div class="filters-grid">
          <div class="filter-field">
            <label for="locust-host">Хост</label>
            <Select
              v-model="host"
              input-id="locust-host"
              :options="['', ...data.hosts]"
              placeholder="Все хосты"
              :filter="data.hosts.length > 6"
              filter-placeholder="Поиск"
              :option-label="(value) => value || 'Все хосты'"
            />
          </div>
          <div class="filter-field">
            <label for="locust-userClass">Класс</label>
            <Select
              v-model="userClass"
              input-id="locust-userClass"
              :options="['', ...data.classes]"
              placeholder="Все классы"
              :filter="data.classes.length > 6"
              filter-placeholder="Поиск"
              :option-label="(value) => value || 'Все классы'"
            />
          </div>
          <div class="filter-field">
            <label for="locust-task">Задача</label>
            <Select
              v-model="task"
              input-id="locust-task"
              :options="['', ...data.tasks]"
              placeholder="Все задачи"
              :filter="data.tasks.length > 6"
              filter-placeholder="Поиск"
              :option-label="(value) => value || 'Все задачи'"
            />
          </div>
          <div class="filter-field">
            <label for="locust-endpoint">Эндпоинт</label>
            <Select
              v-model="endpoint"
              input-id="locust-endpoint"
              :options="[{ label: 'Все эндпоинты', value: null }, ...endpointOptions]"
              option-label="label"
              option-value="value"
              placeholder="Все эндпоинты"
              :filter="endpointOptions.length > 6"
              filter-placeholder="Поиск"
            />
          </div>
          <div class="filter-field">
            <label for="locust-from">Начало периода</label>
            <DateField v-model="from" input-id="locust-from" label="Начало периода" :max="to" />
          </div>
          <div class="filter-field">
            <label for="locust-to">Конец периода</label>
            <DateField v-model="to" input-id="locust-to" label="Конец периода" :min="from" />
          </div>
          <PButton v-if="host || userClass || task || endpoint || from || to" class="filter-reset" @click="reset">
            Сбросить фильтры
          </PButton>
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
            <SelectButton
              v-model="metric"
              :options="options"
              option-label="label"
              option-value="index"
              :allow-empty="false"
              size="small"
              aria-label="Показатель графика"
            />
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
                  <strong
                    ><span v-if="point.run.id === pair.A">A · </span
                    ><span v-else-if="point.run.id === pair.B">B · </span>{{ point.label }}</strong
                  >
                </div>
              </div>
              <span>{{ formatDate(point.run.start_time) }}</span>
            </component>
          </div>
        </section>
        <section class="panel">
          <header class="panel-header">
            <h2 class="panel-title">Сравнение прогонов</h2>
            <strong v-if="endpoint" class="target">{{ endpoint.method }} {{ endpoint.name }}</strong>
          </header>
          <span v-if="!endpoint" class="kpi-note"
            >Выберите эндпоинт в фильтрах или нажмите на операцию в таблице ниже.</span
          >
          <span v-else-if="!base || !compared" class="kpi-note"
            >Для сравнения нужны два прогона с этим эндпоинтом. Попробуйте расширить период или снять другие
            фильтры.</span
          >
          <template v-else>
            <div class="pair">
              <div v-for="(run, side) in { A: base, B: compared }" :key="side" class="filter-field">
                <label :for="'run-' + side">{{
                  side === 'A' ? 'A · Базовый прогон' : 'B · Сравниваемый прогон'
                }}</label>
                <Select
                  v-model="pair[side]"
                  :input-id="'run-' + side"
                  :options="runOptions"
                  option-label="label"
                  option-value="id"
                  :option-disabled="(option) => option.id === pair[side === 'A' ? 'B' : 'A']"
                  :filter="runs.length > 6"
                  filter-placeholder="Поиск по дате или имени"
                />
                <span class="context">
                  {{ run.host || 'Хост неизвестен' }} · {{ scenarioLabel(run) }} ·
                  <RouterLink v-if="run.has_html" :to="reportPath(run)">Отчёт ↗</RouterLink>
                  <span v-else>HTML удалён</span>
                </span>
              </div>
              <PButton severity="secondary" class="filter-reset" @click="swapRuns">⇄ Поменять местами</PButton>
            </div>
            <DataTable
              :value="comparison"
              class="metrics-table"
              aria-live="polite"
              :table-props="{ 'aria-label': 'Сравнение прогонов' }"
            >
              <Column field="label" header="Метрика" />
              <Column field="a" header="A" />
              <Column field="b" header="B" />
              <Column field="change" header="Разница (B − A)">
                <template #body="{ data: row }"
                  ><span :class="row.color">{{ row.change }}</span></template
                >
              </Column>
              <Column field="relative" header="Изменение от A, %">
                <template #body="{ data: row }"
                  ><span :class="row.color">{{ row.relative }}</span></template
                >
              </Column>
            </DataTable>
            <span class="kpi-note"
              >Изменение в процентах считается относительно A. Если A равно нулю или данных нет, показан прочерк.</span
            >
          </template>
        </section>
        <section class="panel">
          <h2 class="panel-title">Операции по хостам и сценариям</h2>
          <DataTable
            v-model:sort-order="p95Order"
            :value="data.operations"
            class="operations metrics-table"
            sort-field="p95"
            :null-sort-order="p95Order"
            scrollable
            scroll-height="26rem"
            :table-props="{ 'aria-label': 'Операции по хостам и сценариям' }"
          >
            <Column header="Операция">
              <template #body="{ data: g }">
                <PButton
                  unstyled
                  type="button"
                  class="operation"
                  title="Показать динамику эндпоинта"
                  @click="endpoint = { method: g.method, name: g.name }"
                >
                  {{ g.method }} {{ g.name }}
                </PButton>
                <small>{{ g.host || 'Не указан' }} · {{ scenarioLabel(g) }}</small>
              </template>
            </Column>
            <Column field="count" header="Прогоны" />
            <Column field="num_requests" header="Запросы">
              <template #body="{ data: g }">{{ fmt(g.num_requests) }}</template>
            </Column>
            <Column field="num_failures" header="Ошибки">
              <template #body="{ data: g }">{{ fmt(g.num_failures) }}</template>
            </Column>
            <Column field="rate" header="Доля ошибок">
              <template #body="{ data: g }">{{ percent(g.rate) }}</template>
            </Column>
            <Column field="avg" header="Среднее, мс">
              <template #body="{ data: g }">{{ fmt(g.avg) }}</template>
            </Column>
            <Column field="p95" header="Последний P95, мс" body-class="p95-cell" sortable>
              <template #body="{ data: g }">{{ fmt(g.p95) }}</template>
            </Column>
            <Column field="delta" header="Δ P95, мс">
              <template #body="{ data: g }">
                <span :class="g.delta == null || g.delta === 0 ? '' : g.delta > 0 ? 'worse' : 'better'">
                  {{ g.delta > 0 ? '+' : '' }}{{ fmt(g.delta) }}
                </span>
              </template>
            </Column>
          </DataTable>
          <span class="kpi-note"
            >Δ P95 в этой таблице сравнивает два последних прогона каждой операции независимо от выбора A и B. Прочерк
            означает, что данных для сравнения нет.</span
          >
        </section>
        <section v-if="data.issues.length" class="panel">
          <h2 class="panel-title">{{ endpoint ? 'Ошибки эндпоинта' : 'Ошибки и исключения по частоте' }}</h2>
          <DataTable
            :value="data.issues"
            class="metrics-table"
            scrollable
            scroll-height="26rem"
            :table-props="{ 'aria-label': 'Ошибки' }"
          >
            <Column field="message" header="Причина" />
            <Column field="runs" header="Прогоны" sortable>
              <template #body="{ data: issue }">{{ issue.runs }} / {{ runs.length }}</template>
            </Column>
            <Column field="count" header="Повторения" sortable>
              <template #body="{ data: issue }">{{ fmt(issue.count) }}</template>
            </Column>
          </DataTable>
        </section>
        <section class="panel">
          <h2 class="panel-title">Прогоны</h2>
          <DataTable
            :value="runs"
            class="metrics-table"
            scrollable
            scroll-height="26rem"
            :table-props="{ 'aria-label': 'Прогоны' }"
          >
            <Column field="start_time" header="Начало" sortable>
              <template #body="{ data: r }">
                <RouterLink v-if="r.has_html" :to="reportPath(r)" :title="r.name"
                  >{{ formatDate(r.start_time) }} ↗</RouterLink
                >
                <template v-else>{{ formatDate(r.start_time) }}<small>HTML удалён</small></template>
              </template>
            </Column>
            <Column field="host" header="Хост" body-class="host-cell">
              <template #body="{ data: r }"
                >{{ r.host || 'Не указан' }}<small>{{ scenarioLabel(r) }}</small></template
              >
            </Column>
            <Column header="Длительность">
              <template #body="{ data: r }">{{
                formatDuration(Date.parse(r.end_time) - Date.parse(r.start_time))
              }}</template>
            </Column>
            <Column field="num_requests" header="Запросы" sortable>
              <template #body="{ data: r }">{{ fmt(r.num_requests) }}</template>
            </Column>
            <Column field="rate" header="Ошибки" sortable>
              <template #body="{ data: r }">{{ percent(r.rate) }}</template>
            </Column>
            <Column field="total_rps" header="Средний RPS" sortable>
              <template #body="{ data: r }">{{ fmt(r.total_rps) }}</template>
            </Column>
            <Column field="p95" header="P95, мс" sortable>
              <template #body="{ data: r }">{{ fmt(r.p95) }}</template>
            </Column>
            <Column field="p99" header="P99, мс" sortable>
              <template #body="{ data: r }">{{ fmt(r.p99) }}</template>
            </Column>
          </DataTable>
        </section>
      </template>
    </div>
  </main>
</template>
<style scoped src="../../assets/style/views/reports/DashboardView.css"></style>
<style scoped src="../../assets/style/components/reports/ReportsDashboard.css"></style>
<style scoped>
.pair {
  display: grid;
  gap: 1rem;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.pair button {
  justify-self: start;
}
.context {
  overflow-wrap: anywhere;
}
@media (max-width: 760px) {
  .pair {
    grid-template-columns: minmax(0, 1fr);
  }
}
.target {
  overflow-wrap: anywhere;
  color: var(--accent-strong);
  font: 0.92rem var(--font-mono);
}
.metrics-table {
  --p-datatable-border-color: var(--border);
  --p-datatable-header-cell-background: var(--surface-2);
  --p-datatable-header-cell-color: var(--text-2);
  --p-datatable-header-cell-selected-background: var(--accent-soft);
  --p-datatable-header-cell-selected-color: var(--accent-strong);
  --p-datatable-header-cell-focus-ring-color: var(--accent);
  --p-datatable-sort-icon-color: var(--accent-strong);
  --p-datatable-sort-icon-active-color: var(--accent-strong);
  --p-datatable-row-background: var(--surface);
  --p-datatable-row-color: var(--text);
  --p-datatable-header-cell-padding: 0.75rem 0.6rem;
  --p-datatable-body-cell-padding: 0.75rem 0.6rem;
  font-size: 0.84rem;
  white-space: nowrap;
}
.metrics-table :deep(th:not(:first-child) .p-datatable-column-header-content) {
  justify-content: flex-end;
}
.metrics-table :deep(td:not(:first-child)) {
  text-align: right;
}
.metrics-table :deep(td:first-child) {
  white-space: normal;
  overflow-wrap: anywhere;
  min-width: 16rem;
}
.metrics-table :deep(.p95-cell) {
  font-weight: 600;
  background: var(--row-selected);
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
  .filters-grid .filter-reset {
    grid-column: 1 / -1;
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
.actions {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  font-size: 0.85rem;
}
.p-selectbutton {
  flex-wrap: wrap;
  --p-togglebutton-background: var(--surface-2);
  --p-togglebutton-color: var(--text-2);
  --p-togglebutton-checked-color: var(--accent-strong);
  --p-togglebutton-content-checked-background: var(--accent-soft);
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
.metrics-table :deep(td.host-cell) {
  white-space: normal;
  overflow-wrap: anywhere;
  min-width: 13rem;
  text-align: left;
}
small {
  display: block;
  color: var(--text-3);
  margin-top: 0.25rem;
  font-size: 0.76rem;
}
.worse {
  color: var(--danger);
}
.better {
  color: var(--success);
}
</style>
