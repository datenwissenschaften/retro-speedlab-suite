<script lang="ts" setup>
import { useToday } from '@/composables/useToday'
import { track } from '@/tracking/analytics'

// ▲ marks a time to beat, ● marks a race at a set hour
const MARKERS = { daily: '▲', challenge: '▲', race_hour: '●' }
const COPIES = [0, 1]
const { items } = useToday()
</script>

<template>
  <aside v-if="items.length" aria-label="Today" class="ticker">
    <div class="ticker-track">
      <ul
        v-for="copy in COPIES"
        :key="copy"
        :aria-hidden="copy > 0"
        :class="{ 'ticker-copy': copy > 0 }"
        class="ticker-list"
      >
        <li v-for="item in items" :key="item.key">
          <a
            :href="item.href"
            :tabindex="copy > 0 ? -1 : undefined"
            class="ticker-item"
            rel="noopener noreferrer"
            target="_blank"
            @click="track('play-click', { game: item.game, source: 'hud' })"
          >
            <span aria-hidden="true" class="text-secondary">{{ MARKERS[item.key] }}</span>
            <span class="text-secondary">{{ item.label }}</span>
            <span aria-hidden="true">·</span>
            <span class="text-text-primary">{{ item.title }}</span>
            <span aria-hidden="true">·</span>
            <span class="text-primary">{{ item.line }}</span>
          </a>
        </li>
      </ul>
    </div>
  </aside>
</template>
