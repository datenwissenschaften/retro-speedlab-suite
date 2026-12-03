<script lang="ts" setup>
import { computed } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import StoryChapter from '@/components/games/StoryChapter.vue'
import TrainingChart from '@/components/search/TrainingChart.vue'
import TurnRateChart from '@/components/search/TurnRateChart.vue'
import WorkerKindChart from '@/components/search/WorkerKindChart.vue'
import { useRequest } from '@/composables/useRequest'
import { countLabel, percentLabel } from '@shared/naming'
import type { LabGame } from '@/games/types'
import { armOf, finished, kindRates, latestOf, meanRate, rewardPoints, usedArms } from '@/search/search'
import { speedlabApi } from '@/services/speedlab'

const props = defineProps<{ game: LabGame; opened: boolean }>()

const search = useRequest(() => props.game.slug, speedlabApi.getGameSearchTurns)
const training = useRequest(() => props.game.slug, speedlabApi.getGameTraining)
const loading = computed(() => search.loading.value || training.loading.value)
const error = computed(() => search.error.value ?? training.error.value)

const turns = computed(() => search.data.value?.turns ?? [])
const done = computed(() => finished(turns.value))
const kinds = computed(() => kindRates(search.data.value?.kinds ?? []))
const rounds = computed(() => training.data.value?.rounds ?? [])
const rewards = computed(() => rewardPoints(rounds.value))
const latest = computed(() => (turns.value.length ? turns.value[turns.value.length - 1] : null))
const arms = computed(() =>
  usedArms(done.value).map((item) => ({ ...item, rate: meanRate(done.value.filter((turn) => turn.arm === item.arm)) })),
)
const summary = computed(() => {
  const rate = meanRate(done.value)
  if (rate !== null) return `${countLabel(Math.round(rate))} frames saved per hour over ${done.value.length} turns`
  return turns.value.length ? 'The first tracked turn is running' : 'Not tracked yet'
})
const learning = computed(() => {
  const entropy = latestOf(rounds.value, 'entropy')
  const variance = latestOf(rounds.value, 'explained_variance')
  const exits = latestOf(rounds.value, 'exit_rate')
  return [
    exits === null ? null : `${percentLabel(exits)} of the episodes found a way out`,
    entropy === null ? null : `entropy ${entropy.toFixed(2)}`,
    variance === null ? null : `explained variance ${variance.toFixed(2)}`,
  ].filter((part) => part !== null)
})
</script>

<template>
  <StoryChapter :game="game.slug" :number="3" :opened="opened" chapter="search" title="The search at work">
    <template #summary>
      <span class="display-type mt-1 block text-xl leading-tight text-text-primary md:text-2xl">{{ summary }}</span>
      <span class="mt-1 block text-sm text-text-secondary">
        Every search turn and every training round of the policy, measured as it runs.
      </span>
    </template>
    <BasePageState v-if="loading" :message="`Loading the search of ${game.title}...`" />
    <BasePageState v-else-if="error" :message="error" />
    <section v-else-if="!turns.length && rewards.length < 2" class="space-y-2">
      <p class="display-type text-xl text-text-primary">Not tracked yet</p>
      <p class="text-sm text-text-secondary">
        The numbers appear within the hour after this game's next search turn starts.
      </p>
    </section>
    <div v-else class="space-y-8">
      <dl class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div v-for="item in arms" :key="item.arm" class="border border-primary/30 p-4">
          <dt class="flex items-center gap-2 text-xs uppercase tracking-widest text-text-secondary">
            <span :style="{ background: item.color }" aria-hidden="true" class="inline-block h-2 w-2 rounded-sm" />
            {{ item.name }}
          </dt>
          <dd class="display-type mt-1 text-lg text-text-primary">
            {{ countLabel(Math.round(item.rate ?? 0)) }} frames saved per hour
          </dd>
          <dd class="mt-1 text-xs text-text-secondary">
            mean of {{ done.filter((turn) => turn.arm === item.arm).length }} finished turns
          </dd>
        </div>
        <div v-if="latest && latest.attempts_per_second !== null" class="border border-primary/30 p-4">
          <dt class="text-xs uppercase tracking-widest text-text-secondary">Attempts per second</dt>
          <dd class="display-type mt-1 text-lg text-text-primary">{{ latest.attempts_per_second.toFixed(1) }}</dd>
          <dd class="mt-1 text-xs text-text-secondary">
            {{ latest.running ? 'in the running turn' : 'in the newest turn' }} · {{ armOf(latest.arm).name }}
          </dd>
        </div>
      </dl>
      <TurnRateChart v-if="turns.length" :turns="turns" />
      <WorkerKindChart v-if="kinds.length" :kinds="kinds" />
      <section v-if="rewards.length > 1" class="space-y-3">
        <TrainingChart :points="rewards" />
        <p v-if="learning.length" class="text-sm text-text-secondary">Newest round: {{ learning.join(' · ') }}.</p>
      </section>
    </div>
  </StoryChapter>
</template>
