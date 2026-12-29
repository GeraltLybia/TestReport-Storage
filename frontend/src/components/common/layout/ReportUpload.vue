<script setup lang="ts">
import Button from 'primevue/button'
defineProps<{ format: 'Allure' | 'Locust'; uploading: boolean }>()
const emit = defineEmits<{ upload: [event: Event] }>()
</script>

<template>
  <Teleport to="#report-upload">
    <Button
      as="label"
      fluid
      class="app-upload"
      :loading="uploading"
      :title="format === 'Allure' ? 'Allure-отчёт в ZIP-архиве' : 'HTML-отчёт Locust'"
    >
      <svg v-if="!uploading" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 16V4M7 9l5-5 5 5" />
        <path d="M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3" />
      </svg>
      <span>{{ uploading ? 'Загрузка…' : 'Загрузить ' + format }}</span>
      <input
        type="file"
        :accept="format === 'Allure' ? '.zip' : '.html'"
        :disabled="uploading"
        @change="emit('upload', $event)"
      />
    </Button>
  </Teleport>
</template>

<style scoped>
.app-upload {
  position: relative;
  white-space: nowrap;
}
.app-upload:focus-within {
  outline: 2px solid var(--accent-border);
}
.app-upload input {
  position: absolute;
  width: 100%;
  height: 100%;
  inset: 0;
  opacity: 0;
  cursor: inherit;
}

svg {
  width: 1.1rem;
  height: 1.1rem;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}
</style>
