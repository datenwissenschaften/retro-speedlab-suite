<script lang="ts" setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { GAMES_URL } from '@/channels'
import LiveStream from '@/components/LiveStream.vue'
import PageHeader from '@/components/PageHeader.vue'
import { useVariant } from '@/engagement/useVariant'
import { vViewOnce } from '@/engagement/viewOnce'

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
</script>

<template>
  <section v-view-once="hero.view" class="hero-stage relative overflow-hidden px-5 py-12 md:px-8 lg:px-12 lg:py-20">
    <div aria-hidden="true" class="hero-backdrop-motion" />
    <PageHeader eyebrow="RetroSpeedLab" :title="copy.title">
      <p>{{ copy.text }}</p>
      <div class="mt-6 flex flex-wrap gap-3">
        <a
          v-view-once="play.view"
          class="action-primary"
          :href="play.link(`${GAMES_URL}/`)"
          rel="noopener noreferrer"
          target="_blank"
          @click="play.goal('play')"
        >
          {{ PLAY_LABELS[play.variant.value] }}
        </a>
        <RouterLink class="action-secondary" to="/how-it-works" @click="hero.goal('click')"> How it works </RouterLink>
        <RouterLink class="action-secondary" to="/progress" @click="hero.goal('click')"> Follow my run </RouterLink>
      </div>
      <dl class="hero-console">
        <div>
          <dt>Games</dt>
          <dd>24 originals, about 5 minutes each</dd>
        </div>
        <div>
          <dt>Proof</dt>
          <dd>Every run replayed on the server</dd>
        </div>
        <div>
          <dt>Live</dt>
          <dd>Day and night on Twitch</dd>
        </div>
      </dl>
      <template #aside>
        <LiveStream class="h-full" />
      </template>
    </PageHeader>
  </section>
</template>
