<script setup lang="ts">
import AppSidebar from '../components/common/layout/AppSidebar.vue'
</script>

<template>
  <div class="main-layout">
    <AppSidebar />
    <div class="main-layout-content">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.main-layout {
  min-height: 100vh;
  display: flex;
  background: var(--surface);
}

.main-layout-content {
  flex: 1;
  min-width: 0;
  background: var(--bg);
}

@media (min-width: 901px) {
  .main-layout-content {
    margin: var(--layout-inset) var(--layout-inset) var(--layout-inset) 0;
    border-radius: var(--layout-radius);
    box-shadow: 0 0 0 1px var(--border), inset 0 2px 6px rgb(0 0 0 / 4%);
  }
}

@media (max-width: 900px) {
  .main-layout {
    flex-direction: column;
  }
}
</style>
