<script setup lang="ts">
import Tag from 'primevue/tag'

defineProps<{ tone: string }>()
const severity: Record<string, string> = {
  passed: 'success',
  fixed: 'success',
  failed: 'danger',
  'new-failure': 'danger',
  broken: 'warn',
  'new-test': 'info',
}
</script>

<template>
  <Tag rounded :severity="severity[tone.toLowerCase()] ?? 'secondary'"><slot /></Tag>
</template>
