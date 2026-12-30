<script setup lang="ts">
import Chart from 'primevue/chart'
import type { ChartOptions } from 'chart.js'
import { chartAxes, useChartPalette } from '../../../../composables/useChartPalette'
import StatusTag from '../../layout/StatusTag.vue'
import Card from 'primevue/card'
import Message from 'primevue/message'
import Panel from 'primevue/panel'
import Timeline from 'primevue/timeline'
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

const rateTone = computed(() => (passRate.value < 70 ? 'failed' : passRate.value < 90 ? 'broken' : 'passed'))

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
    scales: {
      x,
      y: {
        ...y,
        ticks: { ...y.ticks, callback: (n) => formatShortDuration(Number(n)) },
      },
    },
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
    header="Детали теста"
    class="test-details"
    role="dialog"
    :aria-label="`Детали теста ${title.method}`"
    @update:visible="emit('close')"
  >
    <Card>
      <template #title>
        <code>{{ title.method }}</code>
      </template>
      <template v-if="title.module" #subtitle>{{ title.module }}</template>
      <template #content>
        <dl class="test-stats">
          <div>
            <dt>Последний</dt>
            <dd>
              <StatusTag :tone="lastTone">{{ selectedTestDetails.lastStatus }}</StatusTag>
            </dd>
          </div>
          <div>
            <dt>Pass rate</dt>
            <dd>
              <StatusTag :tone="rateTone">{{ passRate }}%</StatusTag>
            </dd>
          </div>
          <div>
            <dt>Прогонов</dt>
            <dd>{{ selectedTestDetails.totalRuns }}</dd>
          </div>
          <div>
            <dt>Инцидентов</dt>
            <dd>{{ selectedTestDetails.incidents }}</dd>
          </div>
        </dl>
      </template>
    </Card>

    <Panel v-if="bars.length" header="Длительность и статус">
      <Chart
        type="bar"
        class="duration-chart"
        :data="durationData"
        :options="durationOptions"
        :canvas-props="{
          role: 'img',
          'aria-label': 'Длительность и статус по прогонам',
        }"
      />
    </Panel>

    <Panel header="История запусков">
      <Message v-if="!entries.length" severity="secondary" size="small">История запусков пуста</Message>
      <Message v-else-if="selectedTestDetails.totalRuns > entries.length" severity="info" size="small">
        Показаны последние {{ entries.length }} из {{ selectedTestDetails.totalRuns }}
      </Message>
      <Timeline
        :value="entries"
        data-key="key"
        :pt="{ eventOpposite: { hidden: true } }"
        :dt="{
          event: { minHeight: '3rem' },
          vertical: { eventContent: { padding: '0 0 1rem 0.75rem' } },
        }"
      >
        <template #content="{ item }">
          <div class="test-event">
            <StatusTag :tone="item.tone">{{ item.status }}</StatusTag>
            <small>{{ item.date }}</small>
            <small>{{ item.environment }}</small>
            <strong class="mono-strong">{{ item.duration }}</strong>
          </div>
          <Message
            v-if="item.message && item.tone !== 'passed'"
            :severity="item.tone === 'failed' ? 'error' : item.tone === 'broken' ? 'warn' : 'secondary'"
            size="small"
            :pt="{ root: { role: 'note', 'aria-live': 'off' } }"
          >
            <code>{{ item.message }}</code>
          </Message>
        </template>
      </Timeline>
    </Panel>
  </Drawer>
</template>

<style src="../../../../assets/style/components/dashboard/TestDetailsPanel.css"></style>
