<script lang="ts" setup>
import { computed } from 'vue'
import { useLivePulse } from '@/composables/useLivePulse'
import { countLabel } from '@shared/naming'
import { gamePulse, labStep } from '@/data/live'
import { localTime } from '@shared/time'

const props = defineProps<{ game: string }>()

const { pulse } = useLivePulse()
const live = computed(() => gamePulse(pulse.value, props.game))
const counted = computed(() => live.value.search?.updated_at ?? live.value.policy?.updated_at ?? null)
const tiles = computed(() => {
  const { search, policy } = live.value
  return [
    search && {
      label: 'Search attempts per minute',
      value: search.attempts_per_minute.toFixed(1),
      note: 'last 10 minutes',
    },
    search && { label: 'Search attempts', value: countLabel(search.attempts_last_hour), note: 'last hour' },
    search && { label: 'Frames saved', value: countLabel(search.frames_saved_last_hour), note: 'last hour' },
    search && { label: 'Records from power-on', value: countLabel(search.records_last_hour), note: 'last hour' },
    policy && { label: 'PPO reward', value: policy.reward.toFixed(1), note: `round ${countLabel(policy.round)}` },
    policy && {
      label: 'PPO loss',
      value: policy.loss === null ? 'Not reported yet' : policy.loss.toFixed(3),
      note: `round ${countLabel(policy.round)}`,
    },
  ].filter((tile) => tile !== null)
})
</script>

<template>
  <section v-if="tiles.length || live.lab" class="space-y-3">
    <div class="space-y-1">
      <h3 class="display-type text-xl tracking-wide text-text-primary">The search right now</h3>
      <p class="text-sm text-text-secondary">
        Counted continuously from search activity<template v-if="counted">
          at {{ localTime(new Date(counted)) }}</template
        >. Shown only while the search reports.
      </p>
    </div>
    <dl v-if="tiles.length" class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <div v-for="tile in tiles" :key="tile.label" class="border border-primary/30 p-4">
        <dt class="text-xs uppercase tracking-widest text-text-secondary">{{ tile.label }}</dt>
        <dd class="display-type mt-1 text-lg text-text-primary tabular-nums">{{ tile.value }}</dd>
        <dd class="mt-1 text-xs text-text-secondary">{{ tile.note }}</dd>
      </div>
    </dl>
    <p v-if="live.lab" class="text-sm text-text-primary">
      <span class="lab-beacon" aria-hidden="true" />Lab run {{ live.lab.stamp }}: {{ labStep(live.lab) }}
    </p>
  </section>
</template>

<style scoped>
.lab-beacon {
  display: inline-block;
  width: 0.55rem;
  height: 0.55rem;
  margin-right: 0.5rem;
  background: var(--mint);
  vertical-align: middle;
}
</style>
