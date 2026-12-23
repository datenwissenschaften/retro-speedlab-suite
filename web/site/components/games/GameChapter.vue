<script lang="ts" setup>
import { Gamepad2 } from 'lucide-vue-next'
import { computed } from 'vue'
import StoryChapter from '@/components/games/StoryChapter.vue'
import { useVariant } from '@/engagement/useVariant'
import { vViewOnce } from '@/engagement/viewOnce'
import { coverUrl, labNumber, playUrl } from '@/games/games'
import type { LabGame } from '@/games/types'
import { track } from '@/tracking/analytics'

const props = defineProps<{ game: LabGame; opened: boolean }>()
const button = useVariant('play_button')
const label = computed(() =>
  button.variant.value === 'race' ? `Race me in ${props.game.title}` : `Press START: ${props.game.title}`,
)

const played = () => {
  track('play-click', { game: props.game.slug })
  button.goal('play')
}

const CONTROLS = [
  ['Arrows', 'move'],
  ['X', 'A'],
  ['Z/Y', 'B'],
  ['Enter', 'START'],
  ['Shift', 'SELECT'],
]
</script>

<template>
  <StoryChapter :game="game.slug" :number="1" :opened="opened" chapter="game" title="The game">
    <template #summary>
      <span class="display-type mt-1 block text-2xl leading-tight text-text-primary md:text-3xl">{{ game.title }}</span>
      <span class="mt-1 block text-sm leading-relaxed text-text-secondary">{{ game.pitch }}</span>
    </template>
    <div class="grid gap-5 sm:grid-cols-[minmax(0,14rem)_minmax(0,1fr)]">
      <img
        :alt="`The cover of ${game.title}`"
        :src="coverUrl(game.slug)"
        class="aspect-[16/15] w-full border border-primary/40 bg-black [image-rendering:pixelated]"
        height="480"
        loading="lazy"
        width="512"
      />
      <div class="min-w-0 space-y-4">
        <p class="pixel-type text-[10px] uppercase tracking-wider text-text-secondary">
          {{ labNumber(game) }} · {{ game.genre }} · v{{ game.version }}
        </p>
        <p class="text-sm leading-relaxed text-text-secondary">
          An AI designed {{ game.title }} as an original 8-bit game. It runs in your browser, so you can race the AI.
        </p>
        <p class="flex flex-wrap gap-x-3 gap-y-1 text-xs text-text-secondary">
          <span v-for="[key, meaning] in CONTROLS" :key="key">
            <kbd class="pixel-type border border-primary/40 px-1 text-[10px] text-text-primary">{{ key }}</kbd>
            {{ meaning }}
          </span>
          <span>gamepads work too</span>
        </p>
        <a
          v-view-once="button.view"
          :href="button.link(playUrl(game.slug))"
          class="action-primary gap-2"
          rel="noopener noreferrer"
          target="_blank"
          @click="played"
        >
          <Gamepad2 aria-hidden="true" class="h-4 w-4" />
          {{ label }}
        </a>
      </div>
    </div>
  </StoryChapter>
</template>
