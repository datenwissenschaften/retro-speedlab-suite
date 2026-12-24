<script lang="ts" setup>
import { computed } from 'vue'
import { Gamepad2 } from 'lucide-vue-next'
import BasePageState from '@/components/BasePageState.vue'
import BoardHistoryChart from '@/components/mining/BoardHistoryChart.vue'
import HumanTimesChart from '@/components/mining/HumanTimesChart.vue'
import LevelSplitsChart from '@/components/mining/LevelSplitsChart.vue'
import StoryChapter from '@/components/games/StoryChapter.vue'
import { useRequest } from '@/composables/useRequest'
import { countLabel } from '@shared/naming'
import { playUrl } from '@/games/games'
import type { LabGame } from '@/games/types'
import { frameSeconds, sideSeries } from '@/mining/mining'
import { speedlabApi } from '@/services/speedlab'
import { stopwatch } from '@shared/runtime'

const props = defineProps<{ game: LabGame; opened: boolean }>()

const { data: duel, loading, error } = useRequest(() => props.game.slug, speedlabApi.getGameHumans)

const aiRecord = computed(() => {
  const points = duel.value === null ? [] : sideSeries(duel.value.board_history, 'ai', props.game.version)
  return points.length ? points[points.length - 1].frames : null
})
const aiCheck = computed(() =>
  duel.value === null ? null : (duel.value.verification.find((row) => row.side === 'ai') ?? null),
)
const humanCheck = computed(() =>
  duel.value === null ? null : (duel.value.verification.find((row) => row.side === 'human') ?? null),
)
const humans = computed(() => (duel.value === null ? [] : duel.value.humans))
const comparedHumans = computed(() =>
  duel.value === null ? 0 : Math.max(0, ...duel.value.splits.map((split) => split.humans)),
)
const summary = computed(() => {
  if (!humans.value.length) return 'No human run yet'
  const best = humans.value[0]
  return `${best.name} ${stopwatch(best.seconds)}${aiRecord.value === null ? '' : ` against the AI's ${stopwatch(frameSeconds(aiRecord.value))}`}`
})
</script>

<template>
  <StoryChapter :game="game.slug" :number="3" :opened="opened" chapter="humans" title="Humans vs the AI">
    <template #summary>
      <span class="display-type mt-1 block text-xl leading-tight text-text-primary md:text-2xl">{{ summary }}</span>
      <span class="mt-1 block text-sm text-text-secondary"> Every run, replayed and verified each night. </span>
    </template>
    <BasePageState v-if="loading" :message="`Loading the board of ${game.title}...`" />
    <BasePageState v-else-if="error" :message="error" />
    <div v-else-if="duel" class="space-y-8">
      <dl class="hud hud-text">
        <div>
          <dt>The AI's record, replayed</dt>
          <dd v-if="aiCheck">
            {{ countLabel(aiCheck.verified) }} of {{ countLabel(aiCheck.replays) }}
            {{ aiCheck.replays === 1 ? 'record' : 'records' }} verified
          </dd>
          <dd v-else>Not replayed yet</dd>
        </div>
        <div>
          <dt>Human runs, replayed</dt>
          <dd v-if="humanCheck">
            {{ countLabel(humanCheck.verified) }} verified · {{ countLabel(humanCheck.rejected) }} rejected
          </dd>
          <dd v-else>No human run yet</dd>
        </div>
      </dl>
      <BoardHistoryChart v-if="duel.board_history.length" :points="duel.board_history" :version="game.version" />
      <HumanTimesChart v-if="humans.length" :ai-frames="aiRecord" :humans="humans" />
      <LevelSplitsChart
        v-if="comparedHumans > 0"
        :median="false"
        :splits="duel.splits"
        text="Both sides replayed and split where the game moves to the next level."
        title="Level by level"
      />
      <section v-if="!humans.length" class="space-y-3">
        <p class="display-type text-xl text-text-primary">No human run yet</p>
        <p class="text-sm text-text-secondary">
          Once someone beats v{{ game.version }}, their time lands here against the AI's, compared level by level.
        </p>
        <a
          :href="playUrl(game.slug)"
          class="inline-flex min-h-11 items-center gap-2 text-sm font-bold text-secondary no-underline hover:underline"
          rel="noopener noreferrer"
          target="_blank"
        >
          <Gamepad2 aria-hidden="true" class="h-4 w-4" />
          Press START: race me
        </a>
      </section>
      <p v-else-if="comparedHumans === 0" class="text-sm text-text-secondary">
        No human run has been replayed level by level yet; runs are verified each night.
      </p>
    </div>
  </StoryChapter>
</template>
