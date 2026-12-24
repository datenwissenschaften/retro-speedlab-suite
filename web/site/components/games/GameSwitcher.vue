<script lang="ts" setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import NewBadge from '@/components/games/NewBadge.vue'
import { coverUrl, gameNumber, gamePath, runStatus, steppedIndex } from '@/games/games'
import type { LabGame } from '@/games/types'
import { track } from '@/tracking/analytics'

const props = defineProps<{ games: LabGame[]; selected: string | null }>()

const list = ref<HTMLElement | null>(null)
const index = computed(() => props.games.findIndex((game) => game.slug === props.selected))
const neighbour = (offset: number) => props.games[(index.value + offset + props.games.length) % props.games.length].slug

const step = (event: KeyboardEvent) => {
  const links = list.value ? [...list.value.querySelectorAll<HTMLAnchorElement>('a')] : []
  const target = steppedIndex(event.key, links.indexOf(event.target as HTMLAnchorElement), links.length)
  if (target === null) return
  event.preventDefault()
  links[target].focus()
}

const revealSelected = async () => {
  await nextTick()
  const current = list.value?.querySelector<HTMLElement>('[aria-current="true"]')
  if (!list.value || !current) return
  list.value.scrollLeft += current.getBoundingClientRect().left - list.value.getBoundingClientRect().left
}

onMounted(revealSelected)
watch(() => props.selected, revealSelected)
</script>

<template>
  <nav aria-label="RetroSpeedLab24 games">
    <div class="mb-2 flex items-center justify-between gap-3">
      <p class="pixel-type text-[10px] uppercase tracking-wider text-secondary">Select game · {{ games.length }}</p>
      <div v-if="index >= 0" class="flex gap-2">
        <RouterLink :to="gamePath(neighbour(-1))" aria-label="Previous game" class="picker-step">◀</RouterLink>
        <RouterLink :to="gamePath(neighbour(1))" aria-label="Next game" class="picker-step">▶</RouterLink>
      </div>
    </div>
    <ol ref="list" class="flex snap-x snap-mandatory gap-3 overflow-x-auto px-1 pb-3 pt-1" @keydown="step">
      <li v-for="game in games" :key="game.slug" class="w-32 shrink-0 snap-start">
        <RouterLink
          :aria-current="game.slug === selected ? 'true' : undefined"
          :to="gamePath(game.slug)"
          class="cartridge flex h-full flex-col gap-1.5 p-1.5 pt-2.5 no-underline"
          @click="track('game-switch', { game: game.slug })"
        >
          <span
            v-if="game.slug === selected"
            aria-hidden="true"
            class="pixel-type absolute left-2.5 top-3.5 z-10 bg-primary px-1 text-[8px] text-bg-default"
          >
            ▶ P1
          </span>
          <img
            :src="coverUrl(game.slug)"
            alt=""
            class="aspect-[16/15] w-full bg-black [image-rendering:pixelated]"
            height="480"
            loading="lazy"
            width="512"
          />
          <span class="flex items-center gap-1.5">
            <span class="pixel-type text-[8px] text-text-secondary">{{ gameNumber(game) }}</span>
            <NewBadge :released="game.released" />
          </span>
          <span class="display-type truncate text-sm leading-tight text-text-primary">{{ game.title }}</span>
          <span v-if="game.live" class="pixel-type text-[8px] uppercase tracking-wider text-secondary">On stream</span>
          <span v-else class="truncate text-[11px] text-text-secondary">{{ runStatus(game) }}</span>
        </RouterLink>
      </li>
    </ol>
  </nav>
</template>
