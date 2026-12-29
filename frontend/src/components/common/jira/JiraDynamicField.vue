<script setup lang="ts">
import Select from 'primevue/select'
import MultiSelect from 'primevue/multiselect'
import InputText from 'primevue/inputtext'
import Textarea from 'primevue/textarea'
import { computed } from 'vue'
import type { JiraField } from '../../../types/jira'
import { isEmptyField, optionLabel, optionValue, sameOption } from '../../../utils/jiraFields'

const props = defineProps<{ field: JiraField; disabled?: boolean; invalid?: boolean }>()
const model = defineModel<unknown>()
const options = computed(() =>
  props.field.allowedValues.map((value) => ({
    label: optionLabel(value),
    value: optionValue(value),
  })),
)
const parent = computed(
  () => props.field.allowedValues.find((v) => sameOption(v, model.value)) as Record<string, unknown> | undefined,
)
const children = computed(() => (Array.isArray(parent.value?.children) ? parent.value.children : []) as unknown[])
const child = computed(() => (model.value as Record<string, unknown> | null)?.child)
function selectChild(value: unknown) {
  model.value = { ...(optionValue(model.value) as object), ...(value != null ? { child: value } : {}) }
}
const text = computed(() => {
  const value = model.value
  if (props.field.control === 'user') return String((value as Record<string, unknown> | null)?.name ?? '')
  if (props.field.control === 'users') return Array.isArray(value) ? value.map((v) => v.name).join(', ') : ''
  if (props.field.control === 'strings') return Array.isArray(value) ? value.join(', ') : ''
  if (props.field.control === 'datetime-local' && value) {
    const date = new Date(String(value))
    if (!Number.isNaN(date.getTime()))
      return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
  }
  return value == null ? '' : String(value)
})
function input(event: Event) {
  // Keep commas while typing a list; convert the completed text on blur/change.
  if (event.type === 'input' && ['users', 'strings'].includes(props.field.control)) return
  const value = (event.target as HTMLInputElement).value
  if (!value) {
    model.value = null
    return
  }
  switch (props.field.control) {
    case 'number':
      model.value = Number(value)
      break
    case 'user':
      model.value = { name: value }
      break
    case 'users':
      model.value = value
        .split(',')
        .map((v) => v.trim())
        .filter(Boolean)
        .map((name) => ({ name }))
      break
    case 'strings':
      model.value = value
        .split(',')
        .map((v) => v.trim())
        .filter(Boolean)
      break
    case 'datetime-local':
      model.value = new Date(value).toISOString()
      break
    default:
      model.value = value
  }
}
</script>

<template>
  <div class="bug-field" :class="{ 'bug-field--wide': field.control === 'textarea' }">
    <label :for="`jira-${field.id}`" class="bug-label"
      >{{ field.name }}<span v-if="field.required" aria-hidden="true"> *</span></label
    >
    <MultiSelect
      v-if="field.control === 'multiselect'"
      :input-id="`jira-${field.id}`"
      :model-value="Array.isArray(model) ? model : []"
      :options="options"
      option-label="label"
      option-value="value"
      :filter="options.length > 6"
      :disabled="disabled"
      :invalid="invalid"
      :aria-required="field.required"
      placeholder="Выберите значения"
      @update:model-value="model = $event"
    />
    <Select
      v-else-if="field.control === 'select' || field.control === 'cascade'"
      :input-id="`jira-${field.id}`"
      :model-value="optionValue(model)"
      :options="options"
      option-label="label"
      option-value="value"
      :filter="options.length > 6"
      :disabled="disabled"
      :invalid="invalid"
      :aria-required="field.required"
      show-clear
      placeholder="Выберите значение"
      @update:model-value="model = $event"
    />
    <Select
      v-else-if="field.control === 'boolean'"
      v-model="model"
      :input-id="`jira-${field.id}`"
      :options="[true, false]"
      :option-label="(value) => (value ? 'Да' : 'Нет')"
      show-clear
      placeholder="Не задано"
      :disabled="disabled"
      :invalid="invalid"
      :aria-required="field.required"
    />
    <Textarea
      v-else-if="field.control === 'textarea'"
      :id="`jira-${field.id}`"
      class="bug-input"
      :model-value="text"
      :disabled="disabled"
      :aria-required="field.required"
      :aria-invalid="invalid || undefined"
      @input="input"
    ></Textarea>
    <InputText
      v-else
      :id="`jira-${field.id}`"
      class="bug-input"
      :type="['number', 'date', 'datetime-local'].includes(field.control) ? field.control : 'text'"
      :step="field.control === 'number' ? (field.schema.type === 'integer' ? '1' : 'any') : undefined"
      :model-value="text"
      :disabled="disabled"
      :aria-required="field.required"
      :aria-invalid="invalid || undefined"
      @input="input"
      @change="input"
    />
    <template v-if="field.control === 'cascade' && children.length">
      <label :for="`jira-${field.id}-child`" class="bug-label">{{ field.name }} — уточнение</label>
      <Select
        :input-id="`jira-${field.id}-child`"
        :options="children"
        :option-label="optionLabel"
        :option-value="optionValue"
        :model-value="child"
        :disabled="disabled"
        show-clear
        placeholder="Без уточнения"
        @update:model-value="selectChild"
      />
    </template>
    <span v-if="['strings', 'users'].includes(field.control)" class="bug-field-note"
      >Несколько значений — через запятую</span
    >
    <span v-if="invalid && isEmptyField(model)" class="bug-field-note tone-failed">Заполните обязательное поле</span>
  </div>
</template>
