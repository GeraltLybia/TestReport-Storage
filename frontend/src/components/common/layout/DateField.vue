<script setup lang="ts">
import { computed } from 'vue'
import DatePicker from 'primevue/datepicker'

defineProps<{ min?: string; max?: string; label: string }>()
const model = defineModel<string>({ required: true })

// Dashboard filters use local calendar days, including across UTC offset changes.
function localDate(day?: string) {
  return day ? new Date(day + 'T00:00:00') : undefined
}
const date = computed({
  get: () => localDate(model.value),
  set(value: Date | null | undefined) {
    model.value = value
      ? [
          value.getFullYear(),
          String(value.getMonth() + 1).padStart(2, '0'),
          String(value.getDate()).padStart(2, '0'),
        ].join('-')
      : ''
  },
})
</script>
<template>
  <DatePicker
    v-model="date"
    :aria-label="label"
    :min-date="localDate(min)"
    :max-date="localDate(max)"
    date-format="dd.mm.yy"
    placeholder="дд.мм.гггг"
    show-button-bar
  />
</template>
