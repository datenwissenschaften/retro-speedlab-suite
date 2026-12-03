<script setup lang="ts">
import { computed } from 'vue'
import { NEXT_SHOWS, nextShows, showTitle, type Show } from './schedule'
import { clockTime } from './speedrun'

const props = defineProps<{ shows: Show[]; now: Date }>()
const upcoming = computed(() => nextShows(props.shows, props.now, NEXT_SHOWS))
</script>

<template>
  <section v-if="upcoming.length > 0" class="panel next-on-stream" aria-label="Next on stream">
    <span class="panel-title">Next on stream</span>
    <ol class="next-on-stream-list">
      <li v-for="show in upcoming" :key="show.starts_at" :class="{ 'next-best-runs': show.best_runs }">
        <span class="next-on-stream-time tabular">{{ clockTime(show.starts_at) }} UTC</span>
        <span class="next-on-stream-game">{{ showTitle(show) }}</span>
      </li>
    </ol>
  </section>
</template>
