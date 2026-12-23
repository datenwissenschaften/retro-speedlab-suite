<script lang="ts" setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { Cog } from 'lucide-vue-next'
import ReplayVerification from '@/components/mining/ReplayVerification.vue'
import HomeBoards from '@/components/home/HomeBoards.vue'
import HomeHero from '@/components/home/HomeHero.vue'
import MusicVideo from '@/components/MusicVideo.vue'
import NextPage from '@/components/NextPage.vue'
import SpeedrunTiles from '@/components/SpeedrunTiles.vue'
import SparkStrip from '@/components/data/SparkStrip.vue'
import SummaryCard from '@/components/SummaryCard.vue'
import { useRequest } from '@/composables/useRequest'
import { mergeOrder } from '@shared/ranking'
import { useRanking } from '@/engagement/useRanking'
import { vViewOnce } from '@/engagement/viewOnce'
import { gamePath } from '@/games/games'
import { TRAILER_URL } from '@/home/trailer'
import { speedlabApi } from '@/services/speedlab'
import { gameLine, progressLine, searchLine } from '@/speedrun/speedrun'
import type { Report } from '@/types/domain'
import { reportLabel } from '@/lab/reportLabel'
import { GAMES_URL } from '@/channels'

const { data: speedrun, loading: speedrunLoading, error: speedrunError } = useRequest(null, speedlabApi.getSpeedrun)
const liveGame = computed(() => speedrun.value?.game?.id ?? null)
const liveReports = (game: string | null): Promise<Report[]> =>
  game === null ? Promise.resolve([]) : speedlabApi.getGameReports(game)
const { data: reports } = useRequest(liveGame, liveReports)

const SECTIONS = ['trailer', 'machine', 'run', 'boards', 'report', 'spark']
const ranking = useRanking('home_sections')
const sections = computed(() => mergeOrder(SECTIONS, ranking.served.value, (section) => section))

const latestReport = computed(() => reports.value?.[0])
const runLink = computed(() => (speedrun.value?.game ? gamePath(speedrun.value.game.id) : '/progress'))
</script>

<template>
  <div class="space-y-16">
    <HomeHero />

    <template v-for="section in sections" :key="section">
      <section
        v-if="section === 'trailer'"
        v-view-once="() => ranking.view(section)"
        aria-labelledby="trailer-title"
        class="space-y-4"
      >
        <div class="flex flex-wrap items-baseline justify-between gap-3">
          <h2 id="trailer-title" class="section-title">24 games. An AI speedruns them.</h2>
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

      <section
        v-else-if="section === 'machine'"
        v-view-once="() => ranking.view(section)"
        aria-labelledby="apparatus-title"
        class="apparatus-showcase panel overflow-hidden"
      >
        <div class="apparatus-visual">
          <div aria-hidden="true" class="gear-field">
            <Cog class="gear gear-one" />
            <Cog class="gear gear-two" />
            <Cog class="gear gear-three" />
          </div>
          <img
            alt="A brass 8-bit console and controller connected to a glowing teal machine in a glass tube"
            class="apparatus-image"
            decoding="async"
            loading="lazy"
            src="/images/backgrounds/learning-machine.webp"
          />
          <span aria-hidden="true" class="steam-puff steam-puff-one" />
          <span aria-hidden="true" class="steam-puff steam-puff-two" />
          <span aria-hidden="true" class="steam-puff steam-puff-three" />
        </div>
        <div class="apparatus-copy">
          <p class="eyebrow">The studio</p>
          <h2 id="apparatus-title" class="display-type mt-3 text-3xl leading-tight text-text-primary md:text-4xl">
            Run by AI agents
          </h2>
          <p class="mt-5 leading-relaxed text-text-secondary">
            My agents design the games, hunt for the fastest run, fix their own bugs and share the results. Everything I
            publish passes automated checks and a critic first. A/B tests try two versions and keep the one that works
            best. One Pause button in Discord stops the whole workshop.
          </p>
          <RouterLink
            class="mt-4 inline-flex min-h-11 items-center text-sm font-bold text-secondary no-underline hover:underline"
            to="/how-it-works"
            @click="ranking.click(section)"
          >
            How it works →
          </RouterLink>
        </div>
      </section>

      <section v-else-if="section === 'run'" v-view-once="() => ranking.view(section)" class="space-y-4">
        <div class="flex flex-wrap items-baseline justify-between gap-3">
          <h2 class="section-title">The run so far</h2>
          <RouterLink
            class="inline-flex min-h-11 items-center text-sm font-bold text-secondary no-underline hover:underline"
            :to="runLink"
            @click="ranking.click(section)"
          >
            The run →
          </RouterLink>
        </div>
        <p v-if="speedrunError" class="text-sm text-text-secondary">{{ speedrunError }}</p>
        <div v-else-if="speedrun" class="panel p-6">
          <p v-if="speedrun.game" class="eyebrow">{{ gameLine(speedrun.game) }}</p>
          <p class="display-type mt-2 text-xl tracking-wide text-text-primary">{{ progressLine(speedrun) }}</p>
          <p class="mt-1 text-sm text-text-secondary">Working on · {{ searchLine(speedrun) }}</p>
          <SpeedrunTiles class="mt-5" :speedrun="speedrun" />
        </div>
        <p v-else-if="!speedrunLoading" class="panel p-6 text-text-secondary">
          No game is live yet. My run shows up here once I start speedrunning my first game.
        </p>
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
        <p class="max-w-3xl text-sm leading-relaxed text-text-secondary">
          One board per game, with my record on it. Win in your browser and save with Discord. Your time counts once the
          server replays it to check it.
        </p>
        <HomeBoards :live-game="liveGame" />
        <ReplayVerification />
      </section>

      <section
        v-else-if="section === 'report' && latestReport"
        v-view-once="() => ranking.view(section)"
        class="space-y-4"
      >
        <div class="flex flex-wrap items-baseline justify-between gap-3">
          <h2 class="section-title">Latest lab report</h2>
          <RouterLink
            :to="runLink"
            class="inline-flex min-h-11 items-center text-sm font-bold text-secondary no-underline hover:underline"
            @click="ranking.click(section)"
          >
            The run →
          </RouterLink>
        </div>
        <SummaryCard :headline="latestReport.headline" :label="reportLabel(latestReport)" :lines="latestReport.lines" />
      </section>

      <SparkStrip v-else-if="section === 'spark'" @view="ranking.view(section)" />
    </template>

    <NextPage
      text="My agents, the owner's Discord channel and what my workshop delivers."
      title="How it works"
      to="/how-it-works"
    />
  </div>
</template>
