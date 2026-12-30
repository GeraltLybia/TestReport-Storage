<script setup lang="ts">
import ProgressBar from 'primevue/progressbar'
import ReportStatusIcon from '../reports/ReportStatusIcon.vue'
import SelectButton from 'primevue/selectbutton'
import PButton from 'primevue/button'
import InputText from 'primevue/inputtext'
import { computed } from 'vue'
import type { LocustReport } from '../../../api/locust'
import { percent, reportPath, successRate } from '../../../utils/locust'
import { formatDate, formatDuration } from '../../../utils/reports'

const props = defineProps<{ reports: LocustReport[]; activeId?: string; busy: boolean }>()
const emit = defineEmits<{ refresh: [] }>()
const collapsed = defineModel<boolean>('collapsed', { required: true })
const query = defineModel<string>('query', { required: true })
const filter = defineModel<string>('filter', { required: true })

const filtered = computed(() =>
  props.reports.filter((r) => {
    if (filter.value !== 'Все' && (filter.value === 'С ошибками') !== Boolean(r.total.num_failures)) return false
    return [r.name, r.host, r.id, r.locustfile, formatDate(r.start_time)]
      .join(' ')
      .toLowerCase()
      .includes(query.value.trim().toLowerCase())
  }),
)
const rows = computed(() =>
  (collapsed.value ? props.reports : filtered.value).map((report) => {
    const rate = successRate(report)
    const rateTone = rate == null ? 'other' : rate < 70 ? 'failed' : rate < 90 ? 'broken' : 'ok'
    return { report, rate, rateTone }
  }),
)
const progressTheme = {
  root: { background: 'var(--bar-failed)' },
  value: { background: 'var(--bar-passed)' },
}
</script>

<template>
  <section class="sidebar" :class="{ 'sidebar--collapsed': collapsed }" aria-label="Список отчётов Locust">
    <div class="sidebar-toolbar">
      <template v-if="!collapsed">
        <label class="sidebar-search"
          ><span class="visually-hidden">Поиск отчётов</span>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="11" cy="11" r="7" />
            <path d="M20 20l-3.5-3.5" />
          </svg>
          <InputText v-model="query" type="search" placeholder="Имя, хост, дата или ID"
        /></label>
        <PButton
          outlined
          size="small"
          severity="secondary"
          class="icon-button"
          :class="{ 'icon-button--spin': busy }"
          aria-label="Обновить список"
          @click="emit('refresh')"
        >
          <svg viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7" /></svg>
        </PButton>
      </template>
      <PButton
        outlined
        size="small"
        severity="secondary"
        class="icon-button"
        :aria-label="collapsed ? 'Развернуть список отчётов' : 'Свернуть список отчётов'"
        @click="collapsed = !collapsed"
      >
        <svg viewBox="0 0 24 24">
          <path :d="collapsed ? 'm13 6 6 6-6 6M6 6l6 6-6 6' : 'm11 6-6 6 6 6M18 6l-6 6 6 6'" />
        </svg>
      </PButton>
    </div>
    <SelectButton
      v-if="!collapsed"
      v-model="filter"
      class="segmented"
      :options="['Все', 'С ошибками', 'Без ошибок']"
      :allow-empty="false"
      aria-label="Фильтр по статусу"
    />
    <p v-if="!collapsed && !filtered.length" class="sidebar-empty">
      {{ busy ? 'Загрузка…' : reports.length ? 'Ничего не найдено' : 'Загрузите первый HTML-отчёт.' }}
    </p>
    <ul :class="collapsed ? 'report-rail' : 'report-list'">
      <li v-for="{ report: r, rate, rateTone } in rows" :key="r.id">
        <RouterLink
          :to="reportPath(r.id)"
          :title="[r.name, r.host || r.locustfile, formatDate(r.start_time), percent(rate)].join(' · ')"
          :class="collapsed ? 'report-rail-item' : 'report-item'"
          :aria-current="activeId === r.id ? 'page' : undefined"
          :active-class="collapsed ? 'report-rail-item--active' : 'report-item--active'"
        >
          <span
            v-if="collapsed"
            class="report-ring"
            :style="{ '--ring-passed': rate ?? 0, '--ring-failed': 100 - (rate ?? 100) }"
          >
            <span>{{ percent(rate) }}</span>
          </span>
          <template v-else>
            <ReportStatusIcon :tone="rate == null ? 'other' : r.total.num_failures ? 'failed' : 'passed'" />
            <span class="report-main">
              <span class="report-name">{{ formatDate(r.start_time) }}</span>
              <span class="report-meta">{{ r.host || r.locustfile }}</span>
              <span class="report-meta">{{ r.name }}</span>
              <span class="report-meta">
                {{ r.total.num_requests.toLocaleString('ru-RU') }} запросов · {{ r.total.total_rps.toFixed(1) }} RPS
              </span>
            </span>
            <span class="report-score">
              <span class="mono-strong" :class="`rate--${rateTone}`">
                {{ percent(rate) }}
              </span>
              <ProgressBar
                v-if="rate != null"
                class="report-bar"
                :value="rate"
                :show-value="false"
                :dt="progressTheme"
                aria-label="Доля успешных запросов"
              />
              <span class="report-meta">{{ formatDuration(Date.parse(r.end_time) - Date.parse(r.start_time)) }}</span>
            </span>
          </template>
        </RouterLink>
      </li>
    </ul>
  </section>
</template>

<style scoped src="../../../assets/style/components/reports/ReportsSidebar.css"></style>
<style scoped src="../../../assets/style/components/reports/ReportListItem.css"></style>
<style scoped>
.segmented {
  grid-template-columns: 0.6fr 1fr 1fr;
}
a {
  text-decoration: none;
}
@media (max-width: 900px) {
  .report-rail {
    flex-direction: row;
    max-width: 100%;
  }
}
</style>
