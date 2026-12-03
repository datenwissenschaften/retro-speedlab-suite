<script lang="ts" setup>
import { computed } from 'vue'
import { useRequest } from '@/composables/useRequest'
import { countLabel, percentLabel } from '@shared/naming'
import { speedlabApi } from '@/services/speedlab'
import { stopwatch } from '@shared/runtime'

const props = defineProps<{ game: string }>()

const { data: insight } = useRequest(() => props.game, speedlabApi.getGameLakehouse)

const tiles = computed(() => {
  const known = insight.value
  if (known === null) return []
  return [
    known.record_seconds === null
      ? { label: 'Levels cleared', value: `${known.levels_cleared} of ${known.levels}` }
      : { label: 'Record', value: stopwatch(known.record_seconds) },
    {
      label: 'Costliest level',
      value:
        known.costliest_level === null || known.costliest_frames === null || known.costliest_share === null
          ? 'No level cleared yet'
          : `${known.costliest_level} · ${countLabel(known.costliest_frames)} frames · ${percentLabel(known.costliest_share)}`,
    },
    {
      label: 'Trimmed since the first clears',
      value:
        known.saved_since_first_clear_seconds === null
          ? 'No level cleared yet'
          : `${known.saved_since_first_clear_seconds.toFixed(1)} s`,
    },
    {
      label: 'Hours searched',
      value: known.hours_searched === null ? 'Not counted yet' : `${known.hours_searched.toFixed(1)} h`,
    },
  ]
})
</script>

<template>
  <section v-if="tiles.length" class="space-y-3">
    <h3 class="display-type text-xl tracking-wide text-text-primary">Game insights, updated hourly</h3>
    <dl class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <div v-for="tile in tiles" :key="tile.label" class="border border-primary/30 p-4">
        <dt class="text-xs uppercase tracking-widest text-text-secondary">{{ tile.label }}</dt>
        <dd class="display-type mt-1 text-lg text-text-primary tabular-nums">{{ tile.value }}</dd>
      </div>
    </dl>
  </section>
</template>
