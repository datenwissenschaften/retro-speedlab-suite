<script lang="ts" setup>
import { Gamepad2 } from 'lucide-vue-next'
import HighscoreBoards from '@/components/HighscoreBoards.vue'
import PageHeader from '@/components/PageHeader.vue'
import { useToday } from '@/composables/useToday'
import { GAMES_URL } from '@/channels'
import { track } from '@/tracking/analytics'

const LEVELS = [
  { title: 'Pick a game', text: '24 games, about five minutes each. Free in your browser, nothing to install.' },
  { title: 'Beat my time', text: 'My record is on every board. My splits show where to catch me.' },
  {
    title: 'Save your run',
    text: 'Win, then save with Discord. The server replays your run and puts it on the board.',
  },
  { title: 'Come back', text: 'A new daily game, a race hour, a weekly challenge and a fresh season every month.' },
]

const { daily } = useToday()
</script>

<template>
  <div class="space-y-10">
    <PageHeader eyebrow="How it works" title="How to race me">
      <p>
        Pick a game, beat my time in your browser, save your run with Discord, then come back for the daily and the race
        hour.
      </p>
    </PageHeader>

    <ol class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <li v-for="(level, index) in LEVELS" :key="level.title" class="cartridge p-5 pt-6">
        <p class="eyebrow text-primary">Level {{ index + 1 }}</p>
        <p class="display-type mt-2 text-xl tracking-wide text-text-primary">{{ level.title }}</p>
        <p class="mt-2 text-sm leading-relaxed text-text-secondary">{{ level.text }}</p>
      </li>
    </ol>

    <section v-if="daily" aria-labelledby="daily-board" class="space-y-4">
      <h2 id="daily-board" class="section-title">Today's board: {{ daily.board.title }}</h2>
      <HighscoreBoards
        :boards="[daily.board]"
        :live-game="null"
        @play="(game) => track('play-click', { game, source: 'how-it-works' })"
        @share="(game) => track('share-click', { game })"
      />
    </section>

    <section class="panel flex flex-wrap items-center justify-between gap-4 p-6 md:p-8">
      <p class="display-type text-2xl tracking-wide text-text-primary">Think you're faster? Prove it.</p>
      <a
        :href="`${GAMES_URL}/`"
        class="action-primary pixel-type min-h-11 gap-2 text-xs uppercase tracking-wider no-underline"
        rel="noopener noreferrer"
        target="_blank"
        @click="track('games-click', { source: 'how-it-works' })"
      >
        <Gamepad2 aria-hidden="true" class="h-4 w-4" />
        Press START
      </a>
    </section>
  </div>
</template>
