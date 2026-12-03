<script lang="ts" setup>
import { computed } from 'vue'
import TweenNumber from '@shared/TweenNumber.vue'
import { labStats } from '@shared/labStats'
import { progressShare } from '@/lab/stats'
import type { LabRunSummary } from '@shared/types'

const props = defineProps<{ runs: LabRunSummary[] }>()

const PERCENT = 100
const stats = computed(() => labStats(props.runs))
const whole = (value: number) => Math.round(value).toLocaleString('en')
const percent = (value: number) => `${Math.round(value)}%`
const hoursTile = computed(() => ({
  label: 'Hours of agent work',
  value: stats.value.hours,
  format: whole,
  note: 'by Claude Code',
}))
const progressTile = computed(() => {
  const shipped = progressShare(props.runs, 'deployed')
  if (shipped === null) return hoursTile.value
  const notes = progressShare(props.runs, 'notes')
  const control = notes === null ? '' : ` vs ${percent(notes.share * PERCENT)} after notes only`
  return {
    label: 'Search moved on',
    value: shipped.share * PERCENT,
    format: percent,
    note: `after a shipped change${control}`,
  }
})
const tiles = computed(() => [
  {
    label: 'Lab runs',
    value: stats.value.runs,
    format: whole,
    note: `${whole(stats.value.hours)} hours of agent work`,
  },
  {
    label: 'Shipped code',
    value: stats.value.shippedShare * PERCENT,
    format: percent,
    note: 'of runs changed what the search does',
  },
  progressTile.value,
  { label: 'Subagent tasks', value: stats.value.subagents, format: whole, note: 'handed off by Claude Code' },
])
</script>

<template>
  <div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
    <article v-for="tile in tiles" :key="tile.label" class="panel p-5">
      <p class="eyebrow text-primary">{{ tile.label }}</p>
      <p class="display-type mt-2 text-3xl text-text-primary tabular-nums md:text-4xl">
        <TweenNumber :format="tile.format" :value="tile.value" />
      </p>
      <p class="mt-1 text-xs text-text-secondary">{{ tile.note }}</p>
    </article>
  </div>
</template>
