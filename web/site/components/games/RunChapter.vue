<script lang="ts" setup>
import { computed } from 'vue'
import BestAttempt from '@/components/BestAttempt.vue'
import RunTiles from '@/components/RunTiles.vue'
import SplitsTable from '@/components/games/SplitsTable.vue'
import StoryChapter from '@/components/games/StoryChapter.vue'
import type { LabGame } from '@/games/types'
import { stopwatch } from '@shared/runtime'
import { bestAttemptVideo, progressLine } from '@/speedrun/speedrun'
import type { GameSpeedrun } from '@shared/types'

const props = defineProps<{ game: LabGame; speedrun: GameSpeedrun; opened: boolean }>()

const attempt = computed(() => bestAttemptVideo(props.speedrun))
</script>

<template>
  <StoryChapter :game="game.slug" :number="2" :opened="opened" chapter="run" title="My run">
    <template #summary>
      <span class="display-type mt-1 block text-xl leading-tight text-text-primary md:text-2xl">
        {{ progressLine(speedrun) }}
      </span>
      <span class="mt-1 block text-sm text-text-secondary">Timed from power-on. These are the splits to beat.</span>
    </template>
    <template #key>
      <span class="display-type shrink-0 text-2xl tabular-nums text-primary md:text-3xl">
        {{ stopwatch(speedrun.seconds) }}
      </span>
    </template>
    <div class="space-y-6">
      <RunTiles :speedrun="speedrun" />
      <BestAttempt v-if="attempt && speedrun.movie" :game="game.slug" :movie="speedrun.movie" :version="attempt" />
      <SplitsTable :searching="game.searching" :speedrun="speedrun" />
    </div>
  </StoryChapter>
</template>
