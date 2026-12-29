<script setup lang="ts">
import PButton from 'primevue/button'
import InputText from 'primevue/inputtext'
import Dialog from 'primevue/dialog'

import type { StabilityDetailItem } from './types'

defineProps<{
  items: StabilityDetailItem[]
  search: string
  title: string
}>()

const emit = defineEmits<{
  close: []
  selectTest: [key: string]
  updateSearch: [value: string]
}>()
</script>

<template>
  <Dialog
    visible
    modal
    dismissable-mask
    :draggable="false"
    class="dashboard-modal"
    :aria-label="title"
    @update:visible="emit('close')"
  >
    <template #container>
      <div class="dashboard-modal-header">
        <div>
          <span class="panel-kicker">Стабильность</span>
          <h3>{{ title }}</h3>
        </div>
        <PButton type="button" class="dashboard-modal-close" aria-label="Закрыть" @click="emit('close')"
          >Закрыть</PButton
        >
      </div>

      <InputText
        autofocus
        :model-value="search"
        type="search"
        class="dashboard-modal-search"
        placeholder="Найти тест по имени"
        aria-label="Найти тест по имени"
        @input="emit('updateSearch', ($event.target as HTMLInputElement).value)"
      />

      <div v-if="items.length" class="dashboard-modal-list">
        <PButton
          v-for="item in items"
          :key="item.key"
          unstyled
          class="dashboard-modal-row"
          type="button"
          @click="emit('selectTest', item.key)"
        >
          <div class="dashboard-modal-row-main">
            <div class="dashboard-modal-row-title">{{ item.name }}</div>
            <div class="dashboard-modal-row-meta">
              последний {{ item.lastStatus }} · {{ item.incidents }} инцидентов · {{ item.totalRuns }} прогонов
            </div>
          </div>
          <strong>{{ item.incidents }}</strong>
        </PButton>
      </div>
      <p v-else class="panel-empty">Для текущего набора фильтров список пуст.</p>
    </template>
  </Dialog>
</template>
