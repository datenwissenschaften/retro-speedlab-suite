<script lang="ts" setup>
import { computed, ref } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import HighscoreBoards from '@/components/HighscoreBoards.vue'
import PageHeader from '@/components/PageHeader.vue'
import WeeklyChallenge from '@/components/WeeklyChallenge.vue'
import { useRequest } from '@/composables/useRequest'
import { ALL_TIME, boardsOf } from '@/highscores/boards'
import { seasonLabel } from '@/highscores/seasons'
import { speedlabApi } from '@/services/speedlab'
import { track } from '@/tracking/analytics'

const period = ref(ALL_TIME)
const { data: boards, loading, error } = useRequest(period, boardsOf)
const { data: speedrun } = useRequest(null, speedlabApi.getSpeedrun)
const { data: challenge } = useRequest(null, speedlabApi.getChallenge)
const { data: seasons } = useRequest(null, speedlabApi.getSeasons)
const liveGame = computed(() => (speedrun.value?.game ? speedrun.value.game.id : null))
const played = (game: string) => track('play-click', { game })
const shared = (game: string) => track('share-click', { game })
</script>

<template>
  <div class="space-y-8">
    <PageHeader eyebrow="Humans vs the AI" title="Beat my time" />
    <p class="-mt-4 max-w-3xl text-base leading-relaxed text-text-secondary">
      My time is on every board. Win a game in your browser and yours goes right next to it.
    </p>
    <WeeklyChallenge v-if="challenge" :challenge="challenge" @play="played" />
    <section class="space-y-4" aria-labelledby="boards-title">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h2 id="boards-title" class="display-type text-2xl text-text-primary">The boards</h2>
        <select
          v-model="period"
          aria-label="Which boards"
          class="min-h-11 border border-primary/40 bg-transparent px-3 font-mono text-sm text-text-primary"
        >
          <option :value="ALL_TIME">All time</option>
          <template v-if="seasons">
            <option v-for="name in seasons" :key="name" :value="name">Season {{ seasonLabel(name) }}</option>
          </template>
        </select>
      </div>
      <p v-if="period !== ALL_TIME" class="text-sm text-text-secondary">
        A new season starts on the 1st of each month at 00:00 UTC.
      </p>
      <BasePageState v-if="loading" message="Loading the boards..." />
      <BasePageState v-else-if="error" :message="error" />
      <HighscoreBoards v-else-if="boards" :boards="boards" :live-game="liveGame" @play="played" @share="shared" />
    </section>
  </div>
</template>
