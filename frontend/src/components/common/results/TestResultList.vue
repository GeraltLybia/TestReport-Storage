<script setup lang="ts">
import PButton from 'primevue/button'
import InputText from 'primevue/inputtext'
import { computed, ref, watch } from 'vue'

import { describeChange, formatDate, formatShortDuration, pluralRu, splitTestName, statusTone } from '../../../utils/reports'
import type { JiraIssueLink } from '../../../types/jira'
import type { ResultChange, ResultChanges, ResultStatusFilter, TestResultItem } from '../../../types/reports'

const props = defineProps<{
  items: TestResultItem[]
  total: number
  loading: boolean
  error: string | null
  incidentsCount?: number
  /** Comparison with previous runs; null when there is no history. */
  changes?: ResultChanges | null
  /** Test key whose history is being loaded, to show a spinner on its button. */
  openingTestKey?: string | null
  /** Show the «create bug» button on failed and broken tests. */
  bugs?: boolean
  /** Jira issues filed for failures, by test id. */
  jiraLinks?: Record<string, JiraIssueLink>
}>()

const statusFilter = defineModel<ResultStatusFilter>('statusFilter', { required: true })

const emit = defineEmits<{
  retry: []
  openTest: [testKey: string]
  createBug: [testId: string]
}>()

const query = ref('')

/**
 * A click on a comparison counter shows exactly those tests: all results are
 * loaded and filtered by their `change` on the client.
 */
const changeFilter = ref<ResultChange | null>(null)

const CHANGE_TITLES: Record<ResultChange, string> = {
  new_failure: 'Новые падения',
  still_failing: 'Падают повторно',
  fixed: 'Починены',
  new_test: 'Новые тесты',
}

function selectChange(change: ResultChange) {
  if (changeFilter.value === change) {
    clearChange()
    return
  }
  changeFilter.value = change
  statusFilter.value = 'all'
}

function clearChange() {
  changeFilter.value = null
}

function setStatus(status: ResultStatusFilter) {
  changeFilter.value = null
  statusFilter.value = status
}

// Another report or run resets the status filter; the change filter goes with it.
watch(statusFilter, (status) => {
  if (status !== 'all') changeFilter.value = null
})
watch(
  () => props.changes,
  (changes) => {
    if (!changes) changeFilter.value = null
  },
)

const changeStats = computed(() => {
  const changes = props.changes
  if (!changes) return []
  return [
    {
      key: 'new-failure',
      change: 'new_failure' as ResultChange,
      count: changes.newFailures,
      label: pluralRu(changes.newFailures, ['новое падение', 'новых падения', 'новых падений']),
    },
    {
      key: 'still-failing',
      change: 'still_failing' as ResultChange,
      count: changes.stillFailing,
      label: pluralRu(changes.stillFailing, ['падает повторно', 'падают повторно', 'падают повторно']),
    },
    {
      key: 'fixed',
      change: 'fixed' as ResultChange,
      count: changes.fixed, label: pluralRu(changes.fixed, ['починен', 'починены', 'починены']),
    },
    {
      key: 'new-test',
      change: 'new_test' as ResultChange,
      count: changes.newTests,
      label: pluralRu(changes.newTests, ['новый тест', 'новых теста', 'новых тестов']),
    },
  ]
})

const visibleChangeStats = computed(() => changeStats.value.filter((stat) => stat.count > 0))

const changesCount = computed(() =>
  props.changes ? props.changes.newFailures + props.changes.fixed : undefined,
)

function previousText(item: TestResultItem) {
  const previous = item.previous
  if (!previous) return 'В истории этого теста ещё не было'
  const when = previous.at ? formatDate(new Date(previous.at).toISOString()) : ''
  return `Ранее: ${previous.status}${when ? ` · ${when}` : ''}${previous.runName ? ` · ${previous.runName}` : ''}`
}

const rows = computed(() => {
  const needle = query.value.trim().toLowerCase()
  return props.items
    .filter((item) => !changeFilter.value || item.change === changeFilter.value)
    .filter(
      (item) =>
        !needle ||
        item.name.toLowerCase().includes(needle) ||
        (item.fullName ?? '').toLowerCase().includes(needle) ||
        (item.message ?? '').toLowerCase().includes(needle),
    )
    .map((item) => {
      const technical = splitTestName(item.fullName || item.name)
      const humanTitle = item.fullName && item.name !== item.fullName ? item.name : null
      return {
        ...item,
        tone: statusTone(item.status),
        title: humanTitle ?? technical.method,
        subtitle: humanTitle ? item.fullName : technical.module,
        durationText: formatShortDuration(item.duration),
        firstLine: item.message?.split('\n')[0] ?? '',
        badge: describeChange(item.change),
        previousText: props.changes ? previousText(item) : '',
        jira: props.jiraLinks?.[item.id] ?? null,
        canBug: !!props.bugs && (item.status === 'failed' || item.status === 'broken'),
      }
    })
})

const changeFilterCount = computed(() =>
  changeFilter.value ? props.items.filter((item) => item.change === changeFilter.value).length : 0,
)

const emptyText = computed(() => {
  if (changeFilter.value) return 'Таких тестов нет.'
  if (statusFilter.value === 'incidents') return 'Падений нет — все тесты прошли.'
  if (statusFilter.value === 'changes') return 'По сравнению с прошлыми запусками ничего не изменилось.'
  return 'Здесь нет результатов.'
})

function openTest(testKey: string | null | undefined) {
  if (testKey) emit('openTest', testKey)
}
</script>

<template>
  <div class="results">
    <div v-if="changes" class="results-changes" aria-label="Сравнение с предыдущими запусками">
      <span class="results-changes-title">По сравнению с прошлым запуском</span>
      <span v-if="!visibleChangeStats.length" class="results-changes-empty">без изменений</span>
      <PButton
        v-for="stat in visibleChangeStats"
        :key="stat.key"
        unstyled
        type="button"
        class="change-stat"
        :class="[`change-stat--${stat.key}`, { 'is-active': changeFilter === stat.change }]"
        :aria-pressed="changeFilter === stat.change"
        :title="changeFilter === stat.change ? 'Сбросить фильтр' : 'Показать эти тесты'"
        @click="selectChange(stat.change)"
      >
        <strong>{{ stat.count }}</strong>
        {{ stat.label }}
      </PButton>
    </div>

    <div class="results-toolbar">
      <div class="results-segmented" role="group" aria-label="Какие результаты показывать">
        <PButton
          unstyled
          type="button"
          :aria-pressed="!changeFilter && statusFilter === 'incidents'"
          @click="setStatus('incidents')"
        >
          Падения<span v-if="incidentsCount !== undefined" class="results-count">{{ incidentsCount }}</span>
        </PButton>
        <PButton
          v-if="changes"
          unstyled
          type="button"
          :aria-pressed="!changeFilter && statusFilter === 'changes'"
          @click="setStatus('changes')"
        >
          Изменения<span class="results-count results-count--neutral">{{ changesCount }}</span>
        </PButton>
        <PButton unstyled type="button" :aria-pressed="!changeFilter && statusFilter === 'all'" @click="setStatus('all')">
          Все тесты
        </PButton>
      </div>
      <label class="results-search">
        <span class="visually-hidden">Поиск по тестам</span>
        <InputText v-model="query" type="search" placeholder="Тест или текст ошибки" />
      </label>
    </div>

    <p v-if="changeFilter" class="results-filter">
      <span>
        {{ CHANGE_TITLES[changeFilter] }}<span class="results-count results-count--neutral">{{ changeFilterCount }}</span>
      </span>
      <PButton unstyled type="button" class="link-button" @click="clearChange()">Сбросить</PButton>
    </p>

    <div v-if="error" class="results-state results-state--error" role="alert">
      <p>{{ error }}</p>
      <PButton unstyled type="button" class="link-button" @click="emit('retry')">Повторить</PButton>
    </div>
    <p v-else-if="loading && !items.length" class="results-state">Загрузка результатов…</p>
    <p v-else-if="!items.length" class="results-state">{{ emptyText }}</p>
    <p v-else-if="!rows.length" class="results-state">Ничего не найдено.</p>

    <ul v-else class="results-list" :class="{ 'results-list--bugs': bugs }" :aria-busy="loading">
      <li v-for="row in rows" :key="row.id" class="result" :class="`result--${row.tone}`">
        <details v-if="row.message" class="result-details">
          <summary class="result-row">
            <span class="result-icon" aria-hidden="true"></span>
            <span class="result-main">
              <span class="result-title-line">
                <span class="result-title">{{ row.title }}</span>
                <span
                  v-if="row.badge"
                  class="change-badge"
                  :class="`change-badge--${row.badge.tone}`"
                  :title="row.previousText"
                >
                  {{ row.badge.label }}
                </span>
                <a
                  v-if="row.jira"
                  class="jira-chip"
                  :href="row.jira.url ?? undefined"
                  target="_blank"
                  rel="noopener"
                  :title="row.jira.summary ?? 'Задача в Jira'"
                  @click.stop
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2 2 12l10 10 10-10zm0 5 5 5-5 5-5-5z" /></svg>
                  {{ row.jira.key }}<template v-if="row.jira.status"> · {{ row.jira.status }}</template>
                </a>
              </span>
              <span v-if="row.subtitle" class="result-subtitle">{{ row.subtitle }}</span>
              <span class="result-first-line">{{ row.firstLine }}</span>
            </span>
            <span class="status-pill" :class="`status-pill--${row.tone}`">{{ row.status }}</span>
            <span class="result-duration">{{ row.durationText }}</span>
            <PButton
              v-if="row.testKey"
              unstyled
              type="button"
              class="result-history"
              :class="{ 'is-loading': openingTestKey === row.testKey }"
              :aria-label="`История теста ${row.title}`"
              title="История теста"
              @click.stop.prevent="openTest(row.testKey)"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5M12 7v5l3 2" /></svg>
            </PButton>
            <span v-else-if="bugs" aria-hidden="true"></span>
            <PButton
              v-if="row.canBug"
              unstyled
              type="button"
              class="result-bug"
              :class="{ 'is-hint': row.change === 'new_failure' && !row.jira }"
              :aria-label="`Создать баг по тесту ${row.title}`"
              :title="row.jira ? 'Баг уже заведён — создать ещё один' : 'Создать баг по этому тесту'"
              @click.stop.prevent="emit('createBug', row.id)"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M8 6a4 4 0 0 1 8 0" />
                <rect x="6" y="6" width="12" height="14" rx="6" />
                <path d="M12 10v10M3 13h3M18 13h3" />
              </svg>
            </PButton>
            <span v-else-if="bugs" aria-hidden="true"></span>
          </summary>
          <div class="result-expanded">
            <pre class="result-message">{{ row.message }}</pre>
            <div class="result-footer">
              <span v-if="row.previousText" class="result-previous">{{ row.previousText }}</span>
              <RouterLink
                v-if="row.signature"
                class="signature-chip"
                :to="{ name: 'dashboard', query: { signature: row.signature } }"
                title="Открыть дашборд с этой сигнатурой"
              >
                <span class="signature-chip-label">Сигнатура</span>
                <span class="signature-chip-text">{{ row.signature }}</span>
                <span aria-hidden="true">→</span>
              </RouterLink>
            </div>
          </div>
        </details>
        <div v-else class="result-row">
          <span class="result-icon" aria-hidden="true"></span>
          <span class="result-main">
            <span class="result-title-line">
              <span class="result-title">{{ row.title }}</span>
              <span
                v-if="row.badge"
                class="change-badge"
                :class="`change-badge--${row.badge.tone}`"
                :title="row.previousText"
              >
                {{ row.badge.label }}
              </span>
              <a
                v-if="row.jira"
                class="jira-chip"
                :href="row.jira.url ?? undefined"
                target="_blank"
                rel="noopener"
                :title="row.jira.summary ?? 'Задача в Jira'"
                @click.stop
              >
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2 2 12l10 10 10-10zm0 5 5 5-5 5-5-5z" /></svg>
                {{ row.jira.key }}<template v-if="row.jira.status"> · {{ row.jira.status }}</template>
              </a>
            </span>
            <span v-if="row.subtitle" class="result-subtitle">{{ row.subtitle }}</span>
          </span>
          <span class="status-pill" :class="`status-pill--${row.tone}`">{{ row.status }}</span>
          <span class="result-duration">{{ row.durationText }}</span>
          <PButton
            v-if="row.testKey"
            unstyled
            type="button"
            class="result-history"
            :class="{ 'is-loading': openingTestKey === row.testKey }"
            :aria-label="`История теста ${row.title}`"
            title="История теста"
            @click="openTest(row.testKey)"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5M12 7v5l3 2" /></svg>
          </PButton>
          <span v-else-if="bugs" aria-hidden="true"></span>
          <PButton
            v-if="row.canBug"
            unstyled
            type="button"
            class="result-bug"
            :class="{ 'is-hint': row.change === 'new_failure' && !row.jira }"
            :aria-label="`Создать баг по тесту ${row.title}`"
            :title="row.jira ? 'Баг уже заведён — создать ещё один' : 'Создать баг по этому тесту'"
            @click.stop.prevent="emit('createBug', row.id)"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M8 6a4 4 0 0 1 8 0" />
              <rect x="6" y="6" width="12" height="14" rx="6" />
              <path d="M12 10v10M3 13h3M18 13h3" />
            </svg>
          </PButton>
          <span v-else-if="bugs" aria-hidden="true"></span>
        </div>
      </li>
    </ul>
    <p v-if="total > items.length" class="results-more muted">Показаны первые {{ items.length }} из {{ total }}</p>
  </div>
</template>

<style scoped src="../../../assets/style/components/results/TestResultList.css"></style>
