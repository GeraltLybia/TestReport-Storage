<script setup lang="ts">
import PButton from 'primevue/button'
import DateField from '../../layout/DateField.vue'
import Select from 'primevue/select'
import { computed } from 'vue'
import type { Endpoint, LocustAnalytics } from '../../../../api/locust'

const props = defineProps<{ data: Pick<LocustAnalytics, 'hosts' | 'classes' | 'tasks' | 'endpoints'> }>()
const emit = defineEmits<{ reset: [] }>()
const host = defineModel<string>('host', { required: true })
const userClass = defineModel<string>('userClass', { required: true })
const task = defineModel<string>('task', { required: true })
const endpoint = defineModel<Endpoint | null>('endpoint', { required: true })
const from = defineModel<string>('from', { required: true })
const to = defineModel<string>('to', { required: true })

const endpoints = computed(() => {
  const list = props.data.endpoints
  const current = endpoint.value
  return current && !list.some((e) => e.method === current.method && e.name === current.name)
    ? [current, ...list]
    : list
})
const endpointOptions = computed(() =>
  endpoints.value.map((value) => ({
    value,
    label: value.method + ' ' + value.name,
  })),
)
</script>

<template>
  <section class="dashboard-filters">
    <div class="filters-grid">
      <div class="filter-field">
        <label for="locust-host">Хост</label>
        <Select
          v-model="host"
          input-id="locust-host"
          :options="['', ...data.hosts]"
          placeholder="Все хосты"
          :filter="data.hosts.length > 6"
          filter-placeholder="Поиск"
          :option-label="(value) => value || 'Все хосты'"
        />
      </div>
      <div class="filter-field">
        <label for="locust-userClass">Класс</label>
        <Select
          v-model="userClass"
          input-id="locust-userClass"
          :options="['', ...data.classes]"
          placeholder="Все классы"
          :filter="data.classes.length > 6"
          filter-placeholder="Поиск"
          :option-label="(value) => value || 'Все классы'"
        />
      </div>
      <div class="filter-field">
        <label for="locust-task">Задача</label>
        <Select
          v-model="task"
          input-id="locust-task"
          :options="['', ...data.tasks]"
          placeholder="Все задачи"
          :filter="data.tasks.length > 6"
          filter-placeholder="Поиск"
          :option-label="(value) => value || 'Все задачи'"
        />
      </div>
      <div class="filter-field">
        <label for="locust-endpoint">Эндпоинт</label>
        <Select
          v-model="endpoint"
          input-id="locust-endpoint"
          :options="[{ label: 'Все эндпоинты', value: null }, ...endpointOptions]"
          option-label="label"
          option-value="value"
          placeholder="Все эндпоинты"
          :filter="endpointOptions.length > 6"
          filter-placeholder="Поиск"
        />
      </div>
      <div class="filter-field">
        <label for="locust-from">Начало периода</label>
        <DateField v-model="from" input-id="locust-from" label="Начало периода" :max="to" />
      </div>
      <div class="filter-field">
        <label for="locust-to">Конец периода</label>
        <DateField v-model="to" input-id="locust-to" label="Конец периода" :min="from" />
      </div>
      <PButton
        v-if="host || userClass || task || endpoint || from || to"
        text
        size="small"
        class="filter-reset"
        @click="emit('reset')"
      >
        Сбросить фильтры
      </PButton>
    </div>
    <span v-if="task || userClass" class="kpi-note"
      >Класс и задача отбирают целые прогоны. В HTML нет связи между задачей и запросом. Для метрик одной операции
      выберите эндпоинт.</span
    >
  </section>
</template>

<style scoped>
@media (min-width: 760px) {
  .filters-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .filters-grid .filter-reset {
    grid-column: 1 / -1;
  }
}
</style>
