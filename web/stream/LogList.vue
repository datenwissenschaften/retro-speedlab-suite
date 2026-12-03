<script setup lang="ts">
import { clockTime } from './speedrun'

defineProps<{ entries: { at: string; kind: string; text: string }[] }>()
</script>

<template>
  <TransitionGroup tag="ol" name="ticker" class="log-list">
    <li v-for="entry in entries" :key="`${entry.at}:${entry.text}`" :class="entry.kind">
      <time>{{ clockTime(entry.at) }}</time>
      <span>{{ entry.text }}</span>
    </li>
  </TransitionGroup>
</template>
