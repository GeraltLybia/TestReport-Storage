<script setup lang="ts">
defineProps<{ format: 'Allure' | 'Locust'; uploading: boolean }>()
const emit = defineEmits<{ upload: [event: Event] }>()
</script>

<template>
  <Teleport to="#report-upload">
    <label
      class="app-upload"
      :class="{ 'app-upload--busy': uploading }"
      :title="format === 'Allure' ? 'Allure-отчёт в ZIP-архиве' : 'HTML-отчёт Locust'"
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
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
    </label>
  </Teleport>
</template>

<style scoped>
.app-upload {
  position: relative;
  white-space: nowrap;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.75rem;
  border-radius: 10px;
  background: var(--btn-primary-bg);
  color: var(--btn-primary-text);
  font-weight: 600;
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-apple);
}

.app-upload:hover {
  background: var(--btn-primary-hover);
}

.app-upload:focus-within {
  outline: 2px solid var(--accent-border);
  outline-offset: 2px;
}

.app-upload--busy {
  opacity: 0.7;
  cursor: progress;
}

.app-upload input {
  position: absolute;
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

@media (max-width: 900px) {
  .app-upload {
    padding: 0 1rem;
  }
}
</style>
