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
    title: 'I build 8‑bit games. Then I race them.',
    text: 'I build 24 original 8-bit games and race them live. Beat my time on the same boards; every run is replay-checked.',
  },
  challenge: {
    title: 'Think you can beat me at my own games?',
    text: '24 original 8-bit games, about five minutes each. Play free in your browser and beat my time.',
  },
}

const hero = useVariant('hero_text')
const copy = computed(() => COPY[hero.variant.value])
const PLAY_LABELS = { play_free: 'Play free', race_the_ai: 'Race me' }

const play = useVariant('hero_play')
const { items } = useToday()
const dailyItem = computed(() => items.value.find((item) => item.key === 'daily') ?? null)
</script>

<template>
  <section v-view-once="hero.view" class="hero-stage relative overflow-hidden px-3 py-10 sm:px-6 md:px-8 lg:py-14">
    <div aria-hidden="true" class="hero-backdrop-motion" />
    <div class="grid items-stretch gap-6 lg:grid-cols-2">
      <div class="title-screen panel flex flex-col justify-center p-6">
        <p class="eyebrow">RetroSpeedLab</p>
        <h1 class="display-type mt-3 text-3xl leading-[1.08] tracking-wide text-text-primary sm:text-5xl">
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
            <li v-if="dailyItem">
              <a
                :href="dailyItem.href"
                class="menu-item title-menu-item"
                rel="noopener noreferrer"
                target="_blank"
                @click="track('play-click', { game: dailyItem.game, source: 'title-menu' })"
              >
                Today's challenge: {{ dailyItem.title }}
              </a>
            </li>
            <li>
              <RouterLink class="menu-item title-menu-item" to="/progress" @click="hero.goal('click')">
                Follow my run
              </RouterLink>
            </li>
          </ul>
        </nav>
      </div>
      <LiveStream class="h-full" />
    </div>
    <div class="dialogue dialogue-wide panel mt-6">
      <img alt="" class="dialogue-portrait" height="48" src="/images/pixel/sprite-ai.webp" width="48" />
      <p class="min-w-0 text-base leading-relaxed text-text-secondary">{{ copy.text }}</p>
    </div>
  </section>
</template>
