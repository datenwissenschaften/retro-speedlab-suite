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
    title: 'AI speedruns its own 8-bit games',
    text: 'RetroSpeedLab is a game studio run by AI agents. They build 24 original 8-bit games and speedrun them live on Twitch, and you race the AI on the same boards. Every run counts only after the server replays it.',
  },
  challenge: {
    title: 'Can you beat the AI at its own games?',
    text: 'AI agents built 24 original 8-bit games of about five minutes each, and an AI speedruns them live on Twitch. Play them in your browser and beat its time. Every run is verified by replay.',
  },
}

const hero = useVariant('hero_text')
const copy = computed(() => COPY[hero.variant.value])
const PLAY_LABELS = { play_free: 'Play free', race_the_ai: 'Race the AI' }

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
        <RouterLink class="action-secondary" to="/progress" @click="hero.goal('click')"> Follow the run </RouterLink>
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
