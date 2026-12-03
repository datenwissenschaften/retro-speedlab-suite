<script setup lang="ts">
import MemoryList from './MemoryList.vue'
import { stopwatch } from '@shared/runtime'

defineProps<{ values: Record<string, number> | null; seconds: number | null }>()
</script>

<template>
  <section class="panel insight-panel memory-panel">
    <span class="panel-title"
      >Game memory<small v-if="seconds !== null"> · at {{ stopwatch(seconds) }}</small></span
    >
    <MemoryList v-if="values && Object.keys(values).length" :values="values" />
    <span v-else class="panel-placeholder">The game memory follows the run as it plays</span>
  </section>
</template>
