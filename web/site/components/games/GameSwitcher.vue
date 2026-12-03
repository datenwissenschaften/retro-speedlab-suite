<script lang="ts" setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import NewBadge from '@/components/games/NewBadge.vue'
import SwitcherControls from '@/components/games/SwitcherControls.vue'
import { coverUrl, gameNumber, gamesInFamily, labNumber, runStatus, steppedIndex } from '@/games/games'
import type { LabGame, SwitcherLayout } from '@/games/types'
import { track } from '@/tracking/analytics'

const props = defineProps<{ games: LabGame[]; selected: string | null }>()

const list = ref<HTMLElement | null>(null)
const family = ref<string | null>(null)
const layout = ref<SwitcherLayout>('cards')
const shown = computed(() => gamesInFamily(props.games, family.value))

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
  const visible = list.value.getBoundingClientRect()
  const target = current.getBoundingClientRect()
  list.value.scrollLeft += target.left - visible.left
  list.value.scrollTop += target.top - visible.top
}

const linkClass = (game: LabGame) =>
  game.slug === props.selected
    ? 'border-primary bg-primary/15 shadow-[inset_0_0_0_1px_var(--color-primary)]'
    : 'border-primary/30 bg-bg-paper/60 hover:border-primary/70'

onMounted(revealSelected)
watch([() => props.selected, layout], revealSelected)
</script>

<template>
  <nav aria-label="RetroSpeedLab24 games">
    <SwitcherControls v-model:family="family" v-model:layout="layout" :games="games" />
    <ol v-if="layout === 'list'" ref="list" class="max-h-[22rem] space-y-1 overflow-y-auto" @keydown="step">
      <li v-for="game in shown" :key="game.slug">
        <RouterLink
          :aria-current="game.slug === selected ? 'true' : undefined"
          :class="linkClass(game)"
          :to="{ query: { game: game.slug } }"
          class="flex min-h-11 items-center gap-3 border px-3 py-1.5 no-underline transition-colors"
          @click="track('game-switch', { game: game.slug })"
        >
          <span class="pixel-type w-8 shrink-0 text-[8px] text-text-secondary">{{ gameNumber(game) }}</span>
          <span class="flex min-w-0 flex-1 flex-col sm:flex-row sm:items-baseline sm:gap-3">
            <span class="display-type truncate text-base leading-tight text-text-primary">{{ game.title }}</span>
            <span class="truncate text-xs text-text-secondary">{{ game.genre }}</span>
          </span>
          <NewBadge :released="game.released" />
          <span v-if="game.live" class="pixel-type shrink-0 text-[8px] uppercase tracking-wider text-secondary">
            On stream
          </span>
        </RouterLink>
      </li>
    </ol>
    <ol
      v-else
      ref="list"
      class="flex snap-x snap-mandatory gap-3 overflow-x-auto pb-3 md:grid md:max-h-[22rem] md:grid-cols-2 md:overflow-x-visible md:overflow-y-auto md:pb-0 lg:grid-cols-3"
      @keydown="step"
    >
      <li v-for="game in shown" :key="game.slug" class="w-36 shrink-0 snap-start md:w-auto">
        <RouterLink
          :aria-current="game.slug === selected ? 'true' : undefined"
          :class="linkClass(game)"
          :to="{ query: { game: game.slug } }"
          class="flex h-full flex-col gap-2 border p-2 no-underline transition-colors md:flex-row md:items-center md:gap-3"
          @click="track('game-switch', { game: game.slug })"
        >
          <img
            :src="coverUrl(game.slug)"
            alt=""
            class="aspect-[16/15] w-full shrink-0 bg-black [image-rendering:pixelated] md:w-16"
            height="480"
            loading="lazy"
            width="512"
          />
          <span class="flex min-w-0 flex-col">
            <span class="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span class="pixel-type text-[8px] uppercase tracking-wider text-text-secondary">
                {{ labNumber(game) }}
              </span>
              <NewBadge :released="game.released" />
            </span>
            <span class="display-type mt-0.5 text-base leading-tight text-text-primary">{{ game.title }}</span>
            <span
              v-if="game.live"
              class="pixel-type mt-1 flex items-center gap-1.5 text-[8px] uppercase tracking-wider text-secondary"
            >
              <span aria-hidden="true" class="h-1.5 w-1.5 animate-pulse rounded-full bg-secondary" />
              On stream
            </span>
            <span
              v-else-if="game.searching"
              class="pixel-type mt-1 flex items-center gap-1.5 text-[8px] uppercase tracking-wider text-secondary"
            >
              <span aria-hidden="true" class="h-1.5 w-1.5 animate-pulse rounded-full bg-secondary" />
              Searching now
            </span>
            <span v-else class="mt-1 text-xs text-text-secondary">{{ runStatus(game) }}</span>
          </span>
        </RouterLink>
      </li>
    </ol>
  </nav>
</template>
