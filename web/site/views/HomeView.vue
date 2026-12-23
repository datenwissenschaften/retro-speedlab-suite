<script lang="ts" setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import HomeBoards from '@/components/home/HomeBoards.vue'
import HomeHero from '@/components/home/HomeHero.vue'
import TodayStrip from '@/components/home/TodayStrip.vue'
import MusicVideo from '@/components/MusicVideo.vue'
import { useRequest } from '@/composables/useRequest'
import { mergeOrder } from '@shared/ranking'
import { VIEWER_ZONE } from '@shared/time'
import { useRanking } from '@/engagement/useRanking'
import { vViewOnce } from '@/engagement/viewOnce'
import { TRAILER_URL } from '@/home/trailer'
import { todayItems, type TodayItem } from '@/home/today'
import { speedlabApi } from '@/services/speedlab'
import { track } from '@/tracking/analytics'
import { GAMES_URL } from '@/channels'

const { data: speedrun } = useRequest(null, speedlabApi.getSpeedrun)
const liveGame = computed(() => speedrun.value?.game?.id ?? null)

const loadToday = () => Promise.all([speedlabApi.getDaily(), speedlabApi.getRaceHour()])
const { data: today, error: todayError } = useRequest(null, loadToday)
const items = computed(() => (today.value === null ? [] : todayItems(today.value[0], today.value[1], VIEWER_ZONE)))

const SECTIONS = ['today', 'boards', 'trailer']
const ranking = useRanking('home_sections')
const sections = computed(() => mergeOrder(SECTIONS, ranking.served.value, (section) => section))

const played = (item: TodayItem) => {
  track('play-click', { game: item.game, source: item.key })
  ranking.click('today')
}
</script>

<template>
  <div class="space-y-16">
    <HomeHero />

    <template v-for="section in sections" :key="section">
      <section
        v-if="section === 'today' && (items.length || todayError)"
        v-view-once="() => ranking.view(section)"
        aria-labelledby="today-title"
        class="space-y-4"
      >
        <h2 id="today-title" class="section-title">Today in the lab</h2>
        <p v-if="todayError" class="text-sm text-text-secondary">{{ todayError }}</p>
        <TodayStrip v-else :items="items" @play="played" />
      </section>

      <section
        v-else-if="section === 'boards'"
        v-view-once="() => ranking.view(section)"
        aria-labelledby="highscore-title"
        class="space-y-4"
      >
        <div class="flex flex-wrap items-baseline justify-between gap-3">
          <h2 id="highscore-title" class="section-title">Humans vs the AI</h2>
          <a
            :href="GAMES_URL"
            class="inline-flex min-h-11 items-center text-sm font-bold text-secondary no-underline hover:underline"
            rel="noopener noreferrer"
            target="_blank"
            @click="ranking.click(section)"
          >
            All games →
          </a>
        </div>
        <p class="text-sm text-text-secondary">My record is on every board. Your turn.</p>
        <HomeBoards :live-game="liveGame" />
      </section>

      <section
        v-else-if="section === 'trailer'"
        v-view-once="() => ranking.view(section)"
        aria-labelledby="trailer-title"
        class="space-y-4"
      >
        <div class="flex flex-wrap items-baseline justify-between gap-3">
          <h2 id="trailer-title" class="section-title">24 games. I speedrun them all.</h2>
          <a
            :href="TRAILER_URL"
            class="inline-flex min-h-11 items-center text-sm font-bold text-secondary no-underline hover:underline"
            rel="noopener noreferrer"
            target="_blank"
            @click="ranking.click(section)"
          >
            Watch on YouTube →
          </a>
        </div>
        <MusicVideo />
      </section>
    </template>

    <RouterLink class="block text-center font-bold text-secondary no-underline hover:underline" to="/how-it-works">
      Peek inside my workshop: how it works →
    </RouterLink>
  </div>
</template>
