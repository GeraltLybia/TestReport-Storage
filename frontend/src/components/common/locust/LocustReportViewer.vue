<script setup lang="ts">
import EntityToolbar, { type ToolbarMenuItem } from '../layout/EntityToolbar.vue'
import { computed } from 'vue'
import { locustUrl, type LocustReport } from '../../../api/locust'
import { successRate } from '../../../utils/locust'
import { formatDate, formatSize } from '../../../utils/reports'

const props = defineProps<{ active?: LocustReport; busy: boolean }>()
const emit = defineEmits<{ remove: [id: string] }>()

const menu = computed<ToolbarMenuItem[]>(() => {
  const r = props.active
  if (!r) return []
  return [
    {
      label: 'Скачать HTML',
      icon: 'download',
      action: () => window.location.assign(locustUrl('/' + r.id + '/download')),
    },
    {
      label: 'Удалить отчёт',
      icon: 'delete',
      danger: true,
      action: () => {
        if (confirm('Удалить отчёт «' + r.name + '» и его показатели из истории?'))
          emit('remove', r.id)
      },
    },
  ]
})
</script>

<template>
  <section class="viewer">
    <template v-if="active">
      <EntityToolbar
        :reset-key="active.id"
        :title="active.name"
        :date-time="formatDate(active.start_time)"
        :user="active.host"
        :tone="active.total.num_failures ? 'failed' : 'passed'"
        :status="active.total.num_failures ? 'С ошибками' : 'Без ошибок'"
        :pass-rate="successRate(active)"
        :counts="[
          { label: 'запросов', value: active.total.num_requests },
          { label: 'ошибок', value: active.total.num_failures, dot: 'failed' },
        ]"
        :meta="[
          { label: 'Сценарий', value: active.locustfile },
          { label: 'Размер', value: formatSize(active.size) },
          { label: 'Загружен', value: formatDate(active.created_at) },
        ]"
        :link="{ label: 'Открыть отдельно', href: locustUrl('/' + active.id + '/view') }"
        :menu="menu"
      />
      <div class="viewer-frame-wrap">
        <iframe
          :key="active.id"
          class="viewer-frame"
          :title="'Locust · ' + active.name"
          sandbox="allow-scripts"
          :src="locustUrl('/' + active.id + '/view')"
        />
      </div>
    </template>
    <div v-else class="viewer-placeholder viewer-placeholder--empty">
      {{ busy ? 'Загрузка…' : 'Нет отчётов для просмотра' }}
    </div>
  </section>
</template>

<style scoped src="../../../assets/style/components/reports/ReportViewer.css"></style>
