<script lang="ts" setup>
import { computed, ref } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import LoadingState from '@/components/LoadingState.vue'
import HighscoreBoards from '@/components/HighscoreBoards.vue'
import PageHeader from '@/components/PageHeader.vue'
import ThemePick from '@/components/ThemePick.vue'
import WeeklyChallenge from '@/components/WeeklyChallenge.vue'
import { useRequest } from '@/composables/useRequest'
import { ALL_TIME, boardsOf } from '@/highscores/boards'
import { championLine, seasonLabel } from '@/highscores/seasons'
import { loadPlayer, player } from '@/players/player'
import { speedlabApi } from '@/services/speedlab'
import { track } from '@/tracking/analytics'

const period = ref(ALL_TIME)
const { data: shown, loading, error } = useRequest(period, boardsOf)
const { data: speedrun } = useRequest(null, speedlabApi.getSpeedrun)
const { data: challenge } = useRequest(null, speedlabApi.getChallenge)
const { data: seasons } = useRequest(null, speedlabApi.getSeasons)
const liveGame = computed(() => (speedrun.value?.game ? speedrun.value.game.id : null))
const played = (game: string) => track('play-click', { game })
const shared = (game: string) => track('share-click', { game })
const themeToPick = computed(() => (player.value === null ? null : player.value.theme_to_pick))
const picked = async (season: string, theme: string) => {
  if (period.value === season && shown.value !== null && shown.value.champion !== null)
    shown.value.champion.theme = theme
  await loadPlayer()
}
</script>

<template>
  <div class="space-y-8">
    <PageHeader eyebrow="Humans vs the AI" title="Beat my time">
      <p>My time is on every board. Win a game in your browser and yours goes right next to it.</p>
    </PageHeader>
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
      <p v-if="shown?.champion" class="font-mono text-sm text-text-primary">{{ championLine(shown.champion) }}</p>
      <ThemePick v-if="themeToPick" :season="themeToPick" @picked="picked" />
      <LoadingState v-if="loading" label="the boards" />
      <BasePageState v-else-if="error" :message="error" />
      <HighscoreBoards v-else-if="shown" :boards="shown.boards" :live-game="liveGame" @play="played" @share="shared" />
    </section>
  </div>
</template>
