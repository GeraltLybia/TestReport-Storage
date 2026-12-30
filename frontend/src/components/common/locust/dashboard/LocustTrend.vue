<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import Chart from 'primevue/chart'
import type { ChartOptions, Plugin } from 'chart.js'
import type { LocustRun } from '../../../../api/locust'
import { useChartPalette, chartAxes } from '../../../../composables/useChartPalette'
import { formatDate } from '../../../../utils/reports'
import { fmt, percent, reportPath, scenarioLabel } from '../../../../utils/locust'

const props = defineProps<{
  runs: LocustRun[]
  metric: { label: string; value: (run: LocustRun) => number | null }
  asPercent: boolean
  pair: { A: string; B: string }
}>()
const router = useRouter()
const palette = useChartPalette()
const points = computed(() =>
  props.runs
    .slice()
    .reverse()
    .map((run) => {
      const value = props.metric.value(run)
      const side = run.id === props.pair.A ? 'A' : run.id === props.pair.B ? 'B' : ''
      const date = formatDate(run.start_time)
      return { run, value, side, date, label: props.asPercent ? percent(value) : fmt(value) }
    }),
)
const chartData = computed(() => {
  const colors = palette.value
  return {
    labels: points.value.map((p) => p.date.split(', ')),
    datasets: [
      {
        label: props.metric.label,
        data: points.value.map((p) => p.value),
        borderColor: colors.accent,
        backgroundColor: colors.fill,
        borderWidth: 2.5,
        fill: true,
        spanGaps: false,
        pointHitRadius: 8,
        pointBackgroundColor: points.value.map((p) => (p.side === 'B' ? colors.warning : colors.accent)),
        pointBorderColor: colors.surface,
        pointBorderWidth: 2,
        pointRadius: points.value.map((p) => (p.side ? 6 : points.value.length > 50 ? 1 : 4)),
        pointHoverRadius: 7,
      },
    ],
  }
})

// Label sparse series directly. On long histories keep the two selected runs visible.
const valueLabels: Plugin<'line'> = {
  id: 'run-values',
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart
    const dense = chartArea.width < points.value.length * 82
    ctx.save()
    ctx.textAlign = 'center'
    ctx.font = '600 12px Onest, sans-serif'
    chart.getDatasetMeta(0).data.forEach((element, index) => {
      const point = points.value[index]
      if (!point || (dense && !point.side)) return
      const label = point.side ? (dense ? point.side : point.side + ' · ' + point.label) : point.label
      const half = ctx.measureText(label).width / 2
      const x = Math.max(half, Math.min(chart.width - half, element.x))
      const y = point.value == null ? chartArea.bottom : element.y
      ctx.fillStyle =
        point.side === 'B' ? palette.value.warning : point.side ? palette.value.highlight : palette.value.text
      ctx.fillText(label, x, y - (dense && point.side === 'B' ? 29 : 14))
    })
    ctx.restore()
  },
}

const options = computed<ChartOptions<'line'>>(() => {
  const { x, y } = chartAxes(palette.value)
  return {
    maintainAspectRatio: false,
    animation: false,
    locale: 'ru-RU',
    layout: { padding: { top: 32 } },
    interaction: { mode: 'index', axis: 'x', intersect: false },
    onHover: (_, hits, chart) => {
      const point = hits[0] && points.value[hits[0].index]
      chart.canvas.style.cursor = point?.run.has_html ? 'pointer' : 'default'
    },
    onClick: (_, hits) => {
      const point = hits[0] && points.value[hits[0].index]
      if (point?.run.has_html) void router.push(reportPath(point.run.id))
    },
    scales: {
      x: { ...x, offset: true },
      y: { ...y, ticks: { ...y.ticks, callback: (n) => (props.asPercent ? percent(Number(n)) : fmt(Number(n))) } },
    },
    plugins: {
      legend: { display: false },
      tooltip: {
        ...palette.value.tooltip,
        callbacks: {
          title: (items) => {
            const point = points.value[items[0]!.dataIndex]!
            return (point.side ? point.side + ' · ' : '') + point.date
          },
          label: (item) => props.metric.label + ' · ' + points.value[item.dataIndex]!.label,
          afterBody: (items) => {
            const { run } = points.value[items[0]!.dataIndex]!
            return [run.host ?? '', scenarioLabel(run)]
          },
        },
      },
    },
  }
})
</script>
<template>
  <Chart
    type="line"
    class="locust-trend"
    :data="chartData"
    :options="options"
    :plugins="[valueLabels]"
    :canvas-props="{ role: 'img', 'aria-label': metric.label + ' по прогонам. Значения доступны в таблице прогонов.' }"
  />
</template>
<style scoped>
.locust-trend {
  height: 17rem;
  min-width: 0;
}
</style>
