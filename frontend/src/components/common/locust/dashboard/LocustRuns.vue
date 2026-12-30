<script setup lang="ts">
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import { formatDate, formatDuration } from '../../../../utils/reports'
import type { LocustRun } from '../../../../api/locust'
import { fmt, percent, scenarioLabel, reportPath } from '../../../../utils/locust'

defineProps<{ runs: LocustRun[] }>()
</script>

<template>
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
          <RouterLink v-if="r.has_html" :to="reportPath(r.id)" :title="r.name"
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

<style scoped>
.metrics-table :deep(td.host-cell) {
  white-space: normal;
  overflow-wrap: anywhere;
  min-width: 13rem;
  text-align: left;
}
</style>
