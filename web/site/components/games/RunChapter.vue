<script lang="ts" setup>
import { computed } from 'vue'
import BestAttempt from '@/components/BestAttempt.vue'
import GameInsightTiles from '@/components/data/GameInsightTiles.vue'
import SearchPulse from '@/components/data/SearchPulse.vue'
import RunTiles from '@/components/RunTiles.vue'
import RunLengthChart from '@/components/lab/RunLengthChart.vue'
import RecordMovie from '@/components/games/RecordMovie.vue'
import SplitsTable from '@/components/games/SplitsTable.vue'
import StoryChapter from '@/components/games/StoryChapter.vue'
import type { LabGame } from '@/games/types'
import type { LabRunSummary } from '@shared/types'
import { stopwatch } from '@shared/runtime'
import { bestAttemptVideo, progressLine } from '@/speedrun/speedrun'
import type { GameSpeedrun } from '@shared/types'

const props = defineProps<{
  game: LabGame
  speedrun: GameSpeedrun
  labRuns: LabRunSummary[]
  opened: boolean
}>()

const attempt = computed(() => bestAttemptVideo(props.speedrun))
</script>

<template>
  <StoryChapter :game="game.slug" :number="2" :opened="opened" chapter="run" title="The run so far">
    <template #summary>
      <span class="display-type mt-1 block text-xl leading-tight text-text-primary md:text-2xl">
        {{ progressLine(speedrun) }}
      </span>
      <span class="mt-1 block text-sm text-text-secondary"> The proven movie, verified and timed from power-on. </span>
    </template>
    <template #key>
      <span class="display-type shrink-0 text-2xl tabular-nums text-primary md:text-3xl">
        {{ stopwatch(speedrun.seconds) }}
      </span>
    </template>
    <div class="space-y-6">
      <RunTiles :speedrun="speedrun" />
      <GameInsightTiles :game="game.slug" />
      <SearchPulse :game="game.slug" />
      <BestAttempt v-if="attempt && speedrun.movie" :game="game.slug" :movie="speedrun.movie" :version="attempt" />
      <RecordMovie :game="game" />
      <section class="space-y-3">
        <h3 class="display-type text-xl tracking-wide text-text-primary">Splits</h3>
        <p class="text-sm text-text-secondary">
          A level is cleared the frame the movie leaves it, and its split is the clock at that frame.
        </p>
        <SplitsTable :searching="game.searching" :speedrun="speedrun" />
      </section>
      <section v-if="speedrun.history && speedrun.history.length > 1" class="space-y-3">
        <h3 class="display-type text-xl tracking-wide text-text-primary">The run over time</h3>
        <p class="text-sm text-text-secondary">
          It grows as the AI proves new parts and shrinks as it trims frames.
          <template v-if="labRuns.some((run) => run.outcome === 'deployed')"
            >Marks show when the lab shipped code.</template
          >
        </p>
        <RunLengthChart :history="speedrun.history" :runs="labRuns" />
      </section>
    </div>
  </StoryChapter>
</template>
