<script lang="ts" setup>
import PressSection from './PressSection.vue'
import MusicVideo from '@/components/MusicVideo.vue'
import { useRequest } from '@/composables/useRequest'
import { coverUrl } from '@/games/games'
import { CHANNELS } from '@/press/press'
import { speedlabApi } from '@/services/speedlab'

const COVER_COUNT = 6

const { data: games } = useRequest(null, speedlabApi.getGames)
</script>

<template>
  <PressSection
    id="media"
    intro="The music video, the channels and the title screens of the games. Every cover links to its full-size PNG."
    title="Media"
  >
    <MusicVideo />
    <ul class="flex flex-wrap gap-3">
      <li v-for="channel in CHANNELS" :key="channel.label">
        <a
          :href="channel.href"
          class="inline-flex min-h-11 items-center border border-primary/40 px-3 py-2 text-sm font-bold no-underline hover:border-secondary"
          rel="noopener noreferrer"
          target="_blank"
        >
          {{ channel.label }}
        </a>
      </li>
    </ul>
    <ul v-if="games" class="grid grid-cols-2 gap-4 md:grid-cols-3">
      <li v-for="game in games.slice(0, COVER_COUNT)" :key="game.slug">
        <a :href="coverUrl(game.slug)" class="block no-underline" download>
          <img
            :alt="`Title screen of ${game.title}`"
            :src="coverUrl(game.slug)"
            class="w-full border border-primary/40"
            height="480"
            loading="lazy"
            width="512"
          />
          <span class="mt-1 block text-sm text-text-secondary">{{ game.title }}</span>
        </a>
      </li>
    </ul>
  </PressSection>
</template>
