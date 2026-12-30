<script setup lang="ts">
defineProps<{ tone: 'passed' | 'failed' | 'broken' | 'other' }>()
</script>

<template>
  <span class="report-icon" :class="`report-icon--${tone}`" aria-hidden="true">
    <svg v-if="tone === 'failed'" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" /></svg>
    <svg v-else-if="tone === 'broken'" viewBox="0 0 24 24"><path d="M12 5v9M12 19v.5" /></svg>
    <svg v-else-if="tone === 'passed'" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7" /></svg>
    <svg v-else viewBox="0 0 24 24"><path d="M6 12h12" /></svg>
  </span>
</template>

<style scoped>
.report-icon {
  display: grid;
  place-items: center;
  width: 1.75rem;
  height: 1.75rem;
  flex-shrink: 0;
  border-radius: 8px;
  background: var(--surface-2);
  color: var(--text-3);
}

.report-icon svg {
  width: 0.85rem;
  height: 0.85rem;
  fill: none;
  stroke: currentColor;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.report-icon--passed {
  background: var(--success-soft);
  color: var(--success);
}

.report-icon--failed {
  background: var(--danger-soft);
  color: var(--danger);
}

.report-icon--broken {
  background: var(--warning-soft);
  color: var(--warning);
}
</style>
