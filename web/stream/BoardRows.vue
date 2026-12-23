<script setup lang="ts">
import { type BoardEntry } from '@shared/highscores'
import { stopwatch } from '@shared/runtime'

defineProps<{ entries: BoardEntry[] }>()
</script>

<template>
  <ol class="highscore-rows">
    <li v-for="entry in entries" :key="entry.place" class="highscore-row" :class="{ ai: entry.ai }">
      <span class="highscore-place">#{{ entry.place }}</span>
      <span class="highscore-name">{{ entry.name }}</span>
      <b v-if="entry.ai" class="highscore-tag">AI</b>
      <span class="highscore-time">{{ stopwatch(entry.seconds) }}</span>
    </li>
  </ol>
</template>
