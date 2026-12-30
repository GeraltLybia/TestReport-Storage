<script setup lang="ts">
import PButton from 'primevue/button'
import Select from 'primevue/select'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import { computed } from 'vue'
import type { Endpoint, LocustRun } from '../../../../api/locust'
import { formatDate } from '../../../../utils/reports'
import { comparisonRow, scenarioLabel, reportPath } from '../../../../utils/locust'

const props = defineProps<{ runs: LocustRun[]; endpoint: Endpoint | null }>()
const pair = defineModel<{ A: string; B: string }>({ required: true })
const base = computed(() => props.runs.find((r) => r.id === pair.value.A))
const compared = computed(() => props.runs.find((r) => r.id === pair.value.B))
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
  props.runs.map((r) => ({
    id: r.id,
    label: formatDate(r.start_time) + ' · ' + r.name + ' · ' + r.id.slice(-8),
  })),
)
</script>

<template>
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
            :model-value="pair[side]"
            :input-id="'run-' + side"
            :options="runOptions"
            option-label="label"
            option-value="id"
            :option-disabled="(option) => option.id === pair[side === 'A' ? 'B' : 'A']"
            :filter="runs.length > 6"
            filter-placeholder="Поиск по дате или имени"
            @update:model-value="pair = { ...pair, [side]: $event }"
          />
          <span class="context">
            {{ run.host || 'Хост неизвестен' }} · {{ scenarioLabel(run) }} ·
            <RouterLink v-if="run.has_html" :to="reportPath(run.id)">Отчёт ↗</RouterLink>
            <span v-else>HTML удалён</span>
          </span>
        </div>
        <PButton text size="small" class="filter-reset" @click="swapRuns">⇄ Поменять местами</PButton>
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
</template>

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
</style>
