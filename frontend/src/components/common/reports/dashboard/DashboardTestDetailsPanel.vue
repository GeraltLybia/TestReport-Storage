<script setup lang="ts">
import Chart from 'primevue/chart'
import type { ChartOptions } from 'chart.js'
import { chartAxes, useChartPalette } from '../../../../composables/useChartPalette'
import StatusTag from '../../layout/StatusTag.vue'
import PButton from 'primevue/button'
import Drawer from 'primevue/drawer'
import { computed } from 'vue'

import { formatDate, formatShortDuration, splitTestName, statusTone } from '../../../../utils/reports'
import type { SelectedTestDetails } from './types'

const props = defineProps<{
  selectedTestDetails: SelectedTestDetails
  normalizeStatus: (value: string | undefined) => string
}>()

const emit = defineEmits<{
  close: []
}>()

const title = computed(() => splitTestName(props.selectedTestDetails.name))
const lastTone = computed(() => statusTone(props.selectedTestDetails.lastStatus))
const passRate = computed(() => {
  const { totalRuns, incidents } = props.selectedTestDetails
  return totalRuns ? Math.round(((totalRuns - incidents) / totalRuns) * 100) : 0
})

const entries = computed(() =>
  props.selectedTestDetails.history.map((entry, index) => {
    const status = props.normalizeStatus(entry.status)
    return {
      key: `${index}-${entry.start ?? 0}`,
      status,
      tone: statusTone(status),
      date: entry.start ? formatDate(new Date(entry.start).toISOString()) : '-',
      duration: formatShortDuration(entry.duration),
      durationMs: entry.duration ?? null,
      environment: entry.environment || 'unknown',
      message: entry.message?.split('\n').slice(0, 6).join('\n').trim() ?? '',
    }
  }),
)

// History comes newest first; the chart reads left-to-right, oldest first.
const palette = useChartPalette()
const bars = computed(() => [...entries.value].reverse())
const durationData = computed(() => ({
  labels: bars.value.map((entry) => entry.date.split(', ')[0]),
  datasets: [
    {
      data: bars.value.map((entry) => entry.durationMs),
      backgroundColor: bars.value.map((entry) => palette.value.status[entry.tone]),
      maxBarThickness: 36,
      borderRadius: 4,
    },
  ],
}))
const durationOptions = computed<ChartOptions<'bar'>>(() => {
  const { x, y } = chartAxes(palette.value)
  return {
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: 'index', intersect: false },
    scales: { x, y: { ...y, ticks: { ...y.ticks, callback: (n) => formatShortDuration(Number(n)) } } },
    plugins: {
      legend: { display: false },
      tooltip: {
        ...palette.value.tooltip,
        callbacks: {
          title: (items) => bars.value[items[0]!.dataIndex]!.date,
          label: (item) => {
            const entry = bars.value[item.dataIndex]!
            return entry.status + ' · ' + entry.duration
          },
        },
      },
    },
  }
})
</script>

<template>
  <Drawer
    visible
    position="right"
    class="drawer"
    role="dialog"
    :aria-label="`Детали теста ${title.method}`"
    @update:visible="emit('close')"
  >
    <template #container>
      <header class="drawer-header">
        <div class="drawer-header-top">
          <span class="drawer-kicker">Детали теста</span>
          <PButton
            autofocus
            type="button"
            outlined
            size="small"
            severity="secondary"
            class="icon-button"
            aria-label="Закрыть"
            @click="emit('close')"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
          </PButton>
        </div>
        <span v-if="title.module" class="drawer-module">{{ title.module }}</span>
        <h2 class="drawer-title">{{ title.method }}</h2>
      </header>

      <div class="drawer-body">
        <div class="drawer-stats">
          <div class="mini-stat">
            <span>Последний</span>
            <StatusTag :tone="lastTone">{{ selectedTestDetails.lastStatus }}</StatusTag>
          </div>
          <div class="mini-stat">
            <span>Pass rate</span>
            <strong :class="`rate--${passRate < 70 ? 'failed' : passRate < 90 ? 'broken' : 'ok'}`"
              >{{ passRate }}%</strong
            >
          </div>
          <div class="mini-stat">
            <span>Прогонов</span>
            <strong>{{ selectedTestDetails.totalRuns }}</strong>
          </div>
          <div class="mini-stat">
            <span>Инцидентов</span>
            <strong>{{ selectedTestDetails.incidents }}</strong>
          </div>
        </div>

        <section v-if="bars.length" class="drawer-section" aria-label="Длительность по прогонам">
          <h3>Длительность и статус</h3>
          <Chart
            type="bar"
            class="duration-chart"
            :data="durationData"
            :options="durationOptions"
            :canvas-props="{ role: 'img', 'aria-label': 'Длительность и статус по прогонам' }"
          />
        </section>

        <section class="drawer-section" aria-label="История запусков">
          <h3>История запусков</h3>
          <p v-if="selectedTestDetails.totalRuns > entries.length" class="drawer-hint">
            Показаны последние {{ entries.length }} из {{ selectedTestDetails.totalRuns }}
          </p>
          <article v-for="entry in entries" :key="entry.key" class="history-card">
            <div class="history-card-top">
              <StatusTag :tone="entry.tone">{{ entry.status }}</StatusTag>
              <span class="history-date">{{ entry.date }}</span>
              <span class="muted">{{ entry.environment }}</span>
              <span class="history-duration">{{ entry.duration }}</span>
            </div>
            <pre
              v-if="entry.message && entry.tone !== 'passed'"
              class="history-message"
              :class="`history-message--${entry.tone}`"
              >{{ entry.message }}</pre>
          </article>
        </section>
      </div>
    </template>
  </Drawer>
</template>

<style src="../../../../assets/style/components/dashboard/TestDetailsPanel.css"></style>
