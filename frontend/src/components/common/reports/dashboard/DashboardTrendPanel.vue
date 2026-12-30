<script setup lang="ts">
import Chart from 'primevue/chart'
import type { ChartOptions } from 'chart.js'
import { chartAxes, useChartPalette } from '../../../../composables/useChartPalette'
import { computed } from 'vue'

import { parseRunLabel } from '../../../../utils/reports'
import type { TrendPoint } from './types'

const props = defineProps<{
  trendPoints: TrendPoint[]
}>()

const emit = defineEmits<{
  openReport: [id: string]
  openRun: [uuid: string]
}>()

function open(point: TrendPoint) {
  if (point.reportId) emit('openReport', point.reportId)
  else emit('openRun', point.key)
}

const palette = useChartPalette()
const statuses = [
  { key: 'passed', label: 'Пройдено' },
  { key: 'failed', label: 'Сбой' },
  { key: 'broken', label: 'Сломано' },
  { key: 'other', label: 'Прочее' },
] as const
const points = computed(() =>
  props.trendPoints.map((point) => ({
    ...point,
    other: Math.max(0, point.total - point.passed - point.failed - point.broken),
  })),
)
const chartData = computed(() => ({
  labels: points.value.map((point) => {
    const { day, time } = parseRunLabel(point.label)
    return [day, time, point.passRate + '%'].filter(Boolean)
  }),
  datasets: statuses.map(({ key, label }) => ({
    label,
    backgroundColor: palette.value.status[key],
    maxBarThickness: 46,
    data: points.value.map((point) => (point.total ? (100 * point[key]) / point.total : 0)),
    borderRadius: 4,
  })),
}))
const options = computed<ChartOptions<'bar'>>(() => {
  const { x, y } = chartAxes(palette.value)
  return {
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: 'index', intersect: false, axis: 'x' },
    onClick: (_, hits) => {
      const hit = hits[0]
      if (hit) open(points.value[hit.index]!)
    },
    scales: {
      x: { ...x, stacked: true },
      y: { ...y, stacked: true, max: 100, ticks: { ...y.ticks, callback: (n) => n + '%' } },
    },
    plugins: {
      legend: { display: false },
      tooltip: {
        ...palette.value.tooltip,
        callbacks: {
          title: (items) => {
            const point = points.value[items[0]!.dataIndex]!
            return [point.label, point.total + ' тестов · пройдено ' + point.passRate + '%']
          },
          label: (item) => {
            const key = statuses[item.datasetIndex]!.key
            return (
              item.dataset.label +
              ' · ' +
              points.value[item.dataIndex]![key] +
              ' (' +
              Math.round(item.parsed.y ?? 0) +
              '%)'
            )
          },
        },
      },
    },
  }
})
</script>

<template>
  <article class="panel panel--trend">
    <header class="panel-header">
      <div>
        <h2 class="panel-title">Тренд прогонов</h2>
        <p class="panel-hint">Последние {{ trendPoints.length }} прогонов · доля статусов</p>
      </div>
      <ul class="chart-legend" aria-label="Легенда">
        <li v-for="status in statuses" :key="status.key">
          <span class="legend-dot" :class="'legend-dot--' + status.key"></span>{{ status.label }}
        </li>
      </ul>
    </header>
    <Chart
      v-if="points.length"
      type="bar"
      class="trend-chart"
      :data="chartData"
      :options="options"
      :canvas-props="{ role: 'img', 'aria-label': 'Доля статусов по прогонам. Нажмите на столбец для просмотра.' }"
    />
    <p v-else class="panel-empty">Нет данных для графика.</p>
    <div v-if="points.length" class="trend-links">
      <button v-for="point in points" :key="point.key" type="button" @click="open(point)">
        {{ point.label }} · {{ point.total }} тестов · пройдено {{ point.passRate }}%
      </button>
    </div>
  </article>
</template>
