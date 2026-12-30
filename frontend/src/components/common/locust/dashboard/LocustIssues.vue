<script setup lang="ts">
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import type { LocustAnalytics } from '../../../../api/locust'
import { fmt } from '../../../../utils/locust'

defineProps<{ issues: LocustAnalytics['issues']; runCount: number; byEndpoint: boolean }>()
</script>

<template>
  <section v-if="issues.length" class="panel">
    <h2 class="panel-title">{{ byEndpoint ? 'Ошибки эндпоинта' : 'Ошибки и исключения по частоте' }}</h2>
    <DataTable
      :value="issues"
      class="metrics-table"
      scrollable
      scroll-height="26rem"
      :table-props="{ 'aria-label': 'Ошибки' }"
    >
      <Column field="message" header="Причина" />
      <Column field="runs" header="Прогоны" sortable>
        <template #body="{ data: issue }">{{ issue.runs }} / {{ runCount }}</template>
      </Column>
      <Column field="count" header="Повторения" sortable>
        <template #body="{ data: issue }">{{ fmt(issue.count) }}</template>
      </Column>
    </DataTable>
  </section>
</template>
