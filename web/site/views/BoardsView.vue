<script lang="ts" setup>
import { computed } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import HighscoreBoards from '@/components/HighscoreBoards.vue'
import PageHeader from '@/components/PageHeader.vue'
import SeasonBoards from '@/components/SeasonBoards.vue'
import WeeklyChallenge from '@/components/WeeklyChallenge.vue'
import { useRequest } from '@/composables/useRequest'
import { speedlabApi } from '@/services/speedlab'
import { track } from '@/tracking/analytics'

const { data: boards, loading, error } = useRequest(null, speedlabApi.getHighscores)
const { data: speedrun } = useRequest(null, speedlabApi.getSpeedrun)
const { data: challenge } = useRequest(null, speedlabApi.getChallenge)
const { data: seasons } = useRequest(null, speedlabApi.getSeasons)
const liveGame = computed(() => (speedrun.value?.game ? speedrun.value.game.id : null))
const title = computed(() => (boards.value ? `All ${boards.value.length} boards` : 'All boards'))
const played = (game: string) => track('play-click', { game })
const shared = (game: string) => track('share-click', { game })
</script>

<template>
  <div class="space-y-8">
    <PageHeader eyebrow="Humans vs the AI" :title="title" />
    <p class="-mt-4 max-w-3xl text-base leading-relaxed text-text-secondary">
      Win a game in your browser and your time goes on its board, right next to mine. Boards follow the collection
      order.
    </p>
    <WeeklyChallenge v-if="challenge" :challenge="challenge" @play="played" />
    <SeasonBoards v-if="seasons" :seasons="seasons" :live-game="liveGame" @play="played" @share="shared" />
    <h2 class="display-type text-2xl text-text-primary">All time</h2>
    <BasePageState v-if="loading" message="Loading the boards..." />
    <BasePageState v-else-if="error" :message="error" />
    <HighscoreBoards v-else-if="boards" :boards="boards" :live-game="liveGame" @play="played" @share="shared" />
  </div>
</template>
