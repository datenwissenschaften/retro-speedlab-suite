<script lang="ts" setup>
import { computed } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import DropoffChart from '@/components/mining/DropoffChart.vue'
import LevelSplitsChart from '@/components/mining/LevelSplitsChart.vue'
import StoryChapter from '@/components/games/StoryChapter.vue'
import { useRequest } from '@/composables/useRequest'
import { countLabel, percentLabel } from '@shared/naming'
import type { LabGame } from '@/games/types'
import { ENOUGH_RUNS, dropoffName, hardestLevel, timedLevels } from '@/mining/dropoff'
import { speedlabApi } from '@/services/speedlab'
import { localDay } from '@shared/time'

const props = defineProps<{ game: LabGame; opened: boolean }>()

const { data: dropoff, loading, error } = useRequest(() => props.game.slug, speedlabApi.getGameDropoff)

const hardest = computed(() => (dropoff.value?.enough ? hardestLevel(dropoff.value.levels) : null))
const timed = computed(() => (dropoff.value?.enough ? timedLevels(dropoff.value.levels) : []))
const counted = computed(() => {
  const found = dropoff.value
  if (found === null || found.since === null) return 'No campaign run has been counted yet'
  const runs = found.runs === 1 ? '1 campaign run' : `${countLabel(found.runs)} campaign runs`
  return `${runs} counted since ${localDay(new Date(found.since))}`
})
const summary = computed(() =>
  hardest.value === null
    ? counted.value
    : `${percentLabel(hardest.value.ended_share)} of runs that reach ${dropoffName(hardest.value)} end there`,
)
</script>

<template>
  <StoryChapter :game="game.slug" :number="6" :opened="opened" chapter="dropoff" title="Where humans give up">
    <template #summary>
      <span class="display-type mt-1 block text-xl leading-tight text-text-primary md:text-2xl">{{ summary }}</span>
      <span class="mt-1 block text-sm text-text-secondary">
        Counted anonymously on the games site and matched with replayed highscore runs.
      </span>
    </template>
    <BasePageState v-if="loading" :message="`Loading where humans stop in ${game.title}...`" />
    <BasePageState v-else-if="error" :message="error" />
    <div v-else-if="dropoff" class="space-y-8">
      <template v-if="dropoff.enough">
        <p class="text-sm text-text-secondary">
          {{ counted }}, {{ countLabel(dropoff.won) }} of them won. A run counts once it leaves the title and ends,
          either with the win or without it.
        </p>
        <DropoffChart :levels="dropoff.levels" />
        <LevelSplitsChart
          v-if="timed.length"
          :median="true"
          :splits="timed"
          text="The median time of the replayed human highscore runs on each level, against the AI's split on the same level."
          title="Time humans spend on each level"
        />
      </template>
      <section v-else class="space-y-3">
        <p class="display-type text-xl text-text-primary">Not enough runs yet</p>
        <p class="text-sm text-text-secondary">
          {{ counted }}. The chart starts at {{ ENOUGH_RUNS }} runs, so a handful of players cannot make a level look
          hard or easy.
        </p>
      </section>
    </div>
  </StoryChapter>
</template>
