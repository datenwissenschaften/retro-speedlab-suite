<script lang="ts" setup>
import { computed } from 'vue'
import { useRequest } from '@/composables/useRequest'
import { countLabel } from '@shared/naming'
import { boardTotals, lastReplay, sideTotals } from '@/mining/mining'
import { speedlabApi } from '@/services/speedlab'
import { localTime } from '@shared/time'

const { data: stats } = useRequest(null, speedlabApi.getVerification)
const { data: boards } = useRequest(null, speedlabApi.getHighscores)

const ai = computed(() => (stats.value === null ? null : sideTotals(stats.value, 'ai')))
const humans = computed(() => (stats.value === null ? null : sideTotals(stats.value, 'human')))
const totals = computed(() => (boards.value === null ? null : boardTotals(boards.value)))
const last = computed(() => (stats.value === null ? null : lastReplay(stats.value)))
</script>

<template>
  <div v-if="ai && humans && totals && last" class="space-y-3">
    <dl class="grid gap-3 sm:grid-cols-2">
      <div class="border border-primary/30 p-4">
        <dt class="text-xs uppercase tracking-widest text-text-secondary">The AI's records</dt>
        <dd class="display-type mt-1 text-lg text-text-primary">
          {{ countLabel(ai.verified) }} of {{ countLabel(totals.aiRecords) }} checked again overnight
        </dd>
      </div>
      <div class="border border-primary/30 p-4">
        <dt class="text-xs uppercase tracking-widest text-text-secondary">Human runs</dt>
        <dd v-if="totals.humanRuns === 0" class="display-type mt-1 text-lg text-text-primary">No human run yet</dd>
        <dd v-else class="display-type mt-1 text-lg text-text-primary">
          {{ countLabel(totals.humanRuns) }} saved · {{ countLabel(humans.verified) }} checked again overnight
        </dd>
      </div>
    </dl>
    <p class="text-xs text-text-secondary">
      A human run is saved only after the game's own verifier replays it, and an AI record only after it replays from
      power-on. Each night every run is checked again; last check {{ localTime(last) }}.
    </p>
  </div>
</template>
