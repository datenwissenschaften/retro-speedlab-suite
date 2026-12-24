<script lang="ts" setup>
import { useToday } from '@/composables/useToday'
import { track } from '@/tracking/analytics'

const ICONS = {
  daily: '/images/pixel/icon-daily.webp',
  challenge: '/images/pixel/icon-record.webp',
  race_hour: '/images/pixel/icon-race.webp',
}
const { items } = useToday()
</script>

<template>
  <aside v-if="items.length" aria-label="Today" class="hud-bar">
    <ul class="container mx-auto flex max-w-screen-xl flex-wrap gap-x-6 px-4">
      <li v-for="item in items" :key="item.key">
        <a
          :href="item.href"
          class="menu-item inline-flex min-h-11 flex-wrap items-center gap-x-2 py-1 no-underline"
          rel="noopener noreferrer"
          target="_blank"
          @click="track('play-click', { game: item.game, source: 'hud' })"
        >
          <img :src="ICONS[item.key]" alt="" class="h-6 w-6 [image-rendering:pixelated]" height="24" width="24" />
          <span class="whitespace-nowrap text-secondary">{{ item.label }}</span>
          <span class="sr-only">{{ item.title }}</span>
          <span class="whitespace-nowrap text-primary">{{ item.line }}</span>
        </a>
      </li>
    </ul>
  </aside>
</template>
