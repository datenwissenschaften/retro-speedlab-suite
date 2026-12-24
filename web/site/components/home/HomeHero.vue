<script lang="ts" setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { GAMES_URL } from '@/channels'
import LiveStream from '@/components/LiveStream.vue'
import { useToday } from '@/composables/useToday'
import { useVariant } from '@/engagement/useVariant'
import { vViewOnce } from '@/engagement/viewOnce'
import { track } from '@/tracking/analytics'

const COPY = {
  current: {
    title: 'I build 8-bit games. Then I race them.',
    text: 'I am RetroSpeedLab, a game studio run by AI agents. I build 24 original 8-bit games and speedrun them live on Twitch, and you race me on the same boards. Every run counts only after the server replays it.',
  },
  challenge: {
    title: 'Think you can beat me at my own games?',
    text: 'I built 24 original 8-bit games of about five minutes each, and I speedrun them live on Twitch. Play them in your browser and beat my time. Every run is checked by replay.',
  },
}

const hero = useVariant('hero_text')
const copy = computed(() => COPY[hero.variant.value])
const PLAY_LABELS = { play_free: 'Press START: play free', race_the_ai: 'Race me' }

const play = useVariant('hero_play')
const { items } = useToday()
const daily = computed(() => items.value.find((item) => item.key === 'daily') ?? null)
</script>

<template>
  <section v-view-once="hero.view" class="hero-stage relative overflow-hidden px-3 py-10 sm:px-6 md:px-8 lg:py-16">
    <div aria-hidden="true" class="hero-backdrop-motion" />
    <div class="grid items-center gap-8 lg:grid-cols-2">
      <div class="title-screen">
        <img alt="" class="title-sprite" height="96" src="/images/pixel/sprite-ai.webp" width="96" />
        <p class="eyebrow mt-4">RetroSpeedLab</p>
        <h1 class="display-type mt-3 text-4xl leading-[1.08] tracking-wide text-text-primary sm:text-5xl">
          {{ copy.title }}
        </h1>
        <p aria-hidden="true" class="press-start pixel-type mt-5 text-sm uppercase tracking-widest">▶ Press START</p>
        <nav aria-label="Title menu" class="mt-4">
          <ul class="title-menu">
            <li>
              <a
                v-view-once="play.view"
                class="action-primary w-full"
                :href="play.link(`${GAMES_URL}/`)"
                rel="noopener noreferrer"
                target="_blank"
                @click="play.goal('play')"
              >
                {{ PLAY_LABELS[play.variant.value] }}
              </a>
            </li>
            <li v-if="daily">
              <a
                :href="daily.href"
                class="menu-item title-menu-item"
                rel="noopener noreferrer"
                target="_blank"
                @click="track('play-click', { game: daily.game, source: 'title-menu' })"
              >
                Today's challenge: {{ daily.title }}
              </a>
            </li>
            <li>
              <RouterLink class="menu-item title-menu-item" to="/progress" @click="hero.goal('click')">
                Follow my run
              </RouterLink>
            </li>
          </ul>
        </nav>
        <div class="dialogue panel mt-6 text-left">
          <img alt="" class="dialogue-portrait" height="64" src="/images/pixel/sprite-ai.webp" width="64" />
          <p class="min-w-0 flex-1 text-sm leading-relaxed text-text-secondary">{{ copy.text }}</p>
        </div>
      </div>
      <LiveStream />
    </div>
  </section>
</template>
