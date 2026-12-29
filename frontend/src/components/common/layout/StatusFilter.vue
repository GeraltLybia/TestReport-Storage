<script setup lang="ts">
import SelectButton from 'primevue/selectbutton'
import type { RunStatusFilter } from '../../../types/reports'

import { computed } from 'vue'

const status = defineModel<RunStatusFilter>({ required: true })
const props = defineProps<{ counts: Record<RunStatusFilter, number> }>()
const options: { key: RunStatusFilter; label: string }[] = [
  { key: 'all', label: 'Все' },
  { key: 'failed', label: 'Failed' },
  { key: 'broken', label: 'Broken' },
  { key: 'passed', label: 'Passed' },
]
const choices = computed(() => options.map((option) => ({ ...option, count: props.counts[option.key] })))
</script>
<template>
  <SelectButton
    v-model="status"
    class="segmented"
    :options="choices"
    option-label="label"
    option-value="key"
    :allow-empty="false"
    aria-label="Фильтр по статусу"
  >
    <template #option="{ option }">
      {{ option.label }}<span v-if="option.count" class="segmented-count">{{ option.count }}</span>
    </template>
  </SelectButton>
</template>
