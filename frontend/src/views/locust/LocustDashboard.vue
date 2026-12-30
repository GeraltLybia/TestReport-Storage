<script setup lang="ts">
import PButton from 'primevue/button'
import SelectButton from 'primevue/selectbutton'
import { computed, ref, watch } from 'vue'
import LocustComparison from '../../components/common/locust/dashboard/LocustComparison.vue'
import LocustFilters from '../../components/common/locust/dashboard/LocustFilters.vue'
import LocustIssues from '../../components/common/locust/dashboard/LocustIssues.vue'
import LocustOperations from '../../components/common/locust/dashboard/LocustOperations.vue'
import LocustRuns from '../../components/common/locust/dashboard/LocustRuns.vue'
import LocustTrend from '../../components/common/locust/dashboard/LocustTrend.vue'
import type { LocustRun } from '../../api/locust'
import { useLocustDashboard } from '../../composables/useLocustDashboard'
import { fmt, percent } from '../../utils/locust'

const { data, runs, loading, error, host, userClass, task, endpoint, from, to, reset, refresh, pair } = useLocustDashboard()
const metric = ref(0)
const p95Order = ref(-1)
watch(endpoint, () => {
  if (metric.value === 4) metric.value = 0
})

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
</script>

<template>
  <main class="dashboard-view">
    <div class="dashboard locust-dashboard">
      <header class="dashboard-head">
        <div class="dashboard-copy">
          <span class="dashboard-eyebrow">Locust</span>
          <h1>Нагрузка и производительность</h1>
          <p>История прогонов стенда · выбрано {{ runs.length }} из {{ data?.indexed ?? 0 }}</p>
        </div>
        <div class="actions">
          <PButton text size="small" class="filter-reset" :disabled="loading" @click="refresh">Обновить</PButton
          ><RouterLink to="/locust/reports">Отчёты ↗</RouterLink>
        </div>
      </header>
      <LocustFilters
        v-if="data?.indexed"
        v-model:host="host"
        v-model:user-class="userClass"
        v-model:task="task"
        v-model:endpoint="endpoint"
        v-model:from="from"
        v-model:to="to"
        :data="data"
        @reset="reset"
      />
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
          <LocustTrend :runs="runs" :metric="options[metric]!" :as-percent="metric === 3" :pair="pair" />
        </section>
        <LocustComparison v-model="pair" :runs="runs" :endpoint="endpoint" />
        <LocustOperations v-model:sort-order="p95Order" :operations="data.operations" @select="endpoint = $event" />
        <LocustIssues :issues="data.issues" :run-count="runs.length" :by-endpoint="!!endpoint" />
        <LocustRuns :runs="runs" />
      </template>
    </div>
  </main>
</template>

<style scoped src="../../assets/style/views/reports/DashboardView.css"></style>
<style src="../../assets/style/components/reports/ReportsDashboard.css"></style>
<style scoped src="../../assets/style/components/locust/LocustDashboard.css"></style>
