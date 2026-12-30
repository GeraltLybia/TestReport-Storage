<script setup lang="ts">
import Chart from 'primevue/chart'
import type { ChartOptions } from 'chart.js'
import { useChartPalette } from '../../../../composables/useChartPalette'
import PButton from 'primevue/button'
import { computed, ref } from 'vue'

import type { AggregateStats, StabilityBucketKey, StabilitySummary } from './types'

const props = defineProps<{
  aggregateStats: AggregateStats
  passRate: number
  stabilitySummary: StabilitySummary
}>()

const emit = defineEmits<{
  openBucket: [bucket: StabilityBucketKey]
}>()

const incidents = computed(() => props.aggregateStats.failed + props.aggregateStats.broken)

const otherResults = computed(() => {
  const { total, passed, failed, broken } = props.aggregateStats
  return Math.max(0, total - passed - failed - broken)
})

const palette = useChartPalette()
const hovered = ref<number | null>(null)
const statuses = computed(
  () =>
    [
      { key: 'passed', label: 'Пройдено', value: props.aggregateStats.passed },
      { key: 'failed', label: 'Сбой', value: props.aggregateStats.failed },
      { key: 'broken', label: 'Сломано', value: props.aggregateStats.broken },
      { key: 'other', label: 'Пропущено и прочее', value: otherResults.value },
    ] as const,
)
const active = computed(() => (hovered.value == null ? null : statuses.value[hovered.value]))
const ringData = computed(() => {
  const colors = palette.value.status
  return {
    labels: statuses.value.map((item) => item.label),
    datasets: [
      {
        data: statuses.value.map((item) => item.value),
        backgroundColor: statuses.value.map((item) => colors[item.key]),
        borderColor: palette.value.surface,
        borderWidth: 2,
        hoverOffset: 3,
      },
    ],
  }
})
const ringOptions: ChartOptions<'doughnut'> = {
  maintainAspectRatio: false,
  animation: false,
  cutout: '75%',
  onHover: (_, hits) => {
    hovered.value = hits[0]?.index ?? null
  },
  plugins: { legend: { display: false }, tooltip: { enabled: false } },
}
</script>

<template>
  <article class="panel panel--health">
    <header class="panel-header">
      <div>
        <h2 class="panel-title">Общая стабильность</h2>
        <p class="panel-hint">{{ aggregateStats.total }} результатов по всем прогонам</p>
      </div>
    </header>

    <div class="health-layout">
      <div class="health-ring" @mouseleave="hovered = null">
        <Chart
          type="doughnut"
          :data="ringData"
          :options="ringOptions"
          class="health-donut"
          :canvas-props="{ role: 'img', 'aria-label': 'Распределение результатов по статусам' }"
        />
        <div class="health-ring-center">
          <strong>{{ active ? active.value : passRate + '%' }}</strong>
          <span>{{ active?.key === 'other' ? 'Прочее' : (active?.label ?? 'пройдено') }}</span>
        </div>
      </div>

      <dl class="health-legend">
        <div v-for="item in statuses" :key="item.key" class="legend-row">
          <dt><span class="legend-dot" :class="'legend-dot--' + item.key"></span>{{ item.label }}</dt>
          <dd>{{ item.value }}</dd>
        </div>
      </dl>
    </div>

    <div class="health-buckets">
      <PButton unstyled type="button" class="health-bucket" @click="emit('openBucket', 'alwaysPassed')">
        <span>Всегда проходят</span>
        <strong class="tone-passed">{{ stabilitySummary.alwaysPassed }}</strong>
      </PButton>
      <PButton unstyled type="button" class="health-bucket" @click="emit('openBucket', 'alwaysFailed')">
        <span>Всегда падают</span>
        <strong class="tone-failed">{{ stabilitySummary.alwaysFailed }}</strong>
      </PButton>
      <PButton unstyled type="button" class="health-bucket" @click="emit('openBucket', 'incidents')">
        <span>Инциденты</span>
        <strong class="tone-broken">{{ incidents }}</strong>
      </PButton>
    </div>
  </article>
</template>
