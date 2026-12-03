<script lang="ts" setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import HighscoreBoards from '@/components/HighscoreBoards.vue'
import { useRequest } from '@/composables/useRequest'
import { mergeOrder } from '@shared/ranking'
import { useRanking } from '@/engagement/useRanking'
import { trackGoal } from '@/engagement/useVariant'
import { featuredBoards } from '@/highscores/highscores'
import { speedlabApi } from '@/services/speedlab'
import { track } from '@/tracking/analytics'

const FEATURED_BOARDS = 6

const props = defineProps<{ liveGame: string | null }>()

const { data: boards, error } = useRequest(null, speedlabApi.getHighscores)
const ranking = useRanking('home_games')
const featured = computed(() =>
  boards.value === null
    ? null
    : featuredBoards(
        mergeOrder(boards.value, ranking.served.value, (board) => board.game),
        props.liveGame,
        FEATURED_BOARDS,
      ),
)

const played = (game: string) => {
  track('play-click', { game })
  ranking.click(game)
  trackGoal('hero_text', 'click')
}
</script>

<template>
  <p v-if="error" class="text-sm text-text-secondary">{{ error }}</p>
  <template v-else-if="boards && featured">
    <HighscoreBoards
      :boards="featured"
      :live-game="liveGame"
      @play="played"
      @share="(game) => track('share-click', { game })"
      @view="ranking.view"
    />
    <RouterLink
      v-if="boards.length > featured.length"
      class="inline-flex min-h-11 items-center text-sm font-bold text-secondary no-underline hover:underline"
      to="/boards"
    >
      All {{ boards.length }} boards →
    </RouterLink>
  </template>
</template>
