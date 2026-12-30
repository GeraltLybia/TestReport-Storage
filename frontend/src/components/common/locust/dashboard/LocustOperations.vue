<script setup lang="ts">
import PButton from 'primevue/button'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import type { Endpoint, LocustAnalytics } from '../../../../api/locust'
import { fmt, percent, scenarioLabel } from '../../../../utils/locust'

defineProps<{ operations: LocustAnalytics['operations'] }>()
const emit = defineEmits<{ select: [endpoint: Endpoint] }>()
const p95Order = defineModel<number>('sortOrder', { required: true })
</script>

<template>
  <section class="panel">
    <h2 class="panel-title">Операции по хостам и сценариям</h2>
    <DataTable
      v-model:sort-order="p95Order"
      :value="operations"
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
            type="button"
            link
            class="operation"
            title="Показать динамику эндпоинта"
            @click="emit('select', { method: g.method, name: g.name })"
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
</template>

<style scoped>
.metrics-table :deep(.p95-cell) {
  font-weight: 600;
  background: var(--row-selected);
}
.operation {
  padding: 0;
  text-align: left;
  font-size: inherit;
  overflow-wrap: anywhere;
}
</style>
