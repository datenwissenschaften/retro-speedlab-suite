<script lang="ts" setup>
import { isNew } from '@shared/release'

defineProps<{ released: string }>()
</script>

<template>
  <span
    v-if="isNew(released, new Date())"
    class="pixel-type shrink-0 border border-primary px-1 py-0.5 text-[8px] uppercase leading-none tracking-wider text-primary"
  >
    New
  </span>
</template>
