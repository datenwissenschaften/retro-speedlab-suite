<script lang="ts" setup>
import { computed } from 'vue'
import { Gamepad2 } from 'lucide-vue-next'
import { coverUrl, playUrl } from '@/games/games'
import { arcadeRows } from '@/highscores/highscores'
import ShareButton from '@/share/ShareButton.vue'
import { recordShareUrl } from '@/share/share'
import type { Board } from '@shared/highscores'
import { stopwatch } from '@shared/runtime'
import { track } from '@/tracking/analytics'

const props = defineProps<{ board: Board }>()
const rows = computed(() => arcadeRows(props.board))
const shown = computed(() =>
  [...(rows.value.record === null ? [] : [rows.value.record]), ...rows.value.humans].sort(
    (one, other) => one.place - other.place,
  ),
)
</script>

<template>
  <section aria-labelledby="daily-board" class="cartridge grid gap-5 p-5 pt-6 sm:grid-cols-[9rem_minmax(0,1fr)]">
    <img
      :alt="`The cover of ${board.title}`"
      :src="coverUrl(board.game)"
      class="aspect-[16/15] w-36 border-2 border-primary/50 bg-black [image-rendering:pixelated] sm:w-full"
      height="480"
      loading="lazy"
      width="512"
    />
    <div class="min-w-0 space-y-4">
      <div>
        <p class="eyebrow">Today's board</p>
        <h2 id="daily-board" class="display-type mt-1 text-2xl tracking-wide text-text-primary">{{ board.title }}</h2>
      </div>
      <ol class="arcade-table">
        <li v-for="entry in shown" :key="entry.place" :class="{ 'arcade-record': entry.ai }" class="arcade-row">
          <span>#{{ entry.place }}</span>
          <span class="truncate">{{ entry.ai ? 'Record to beat' : entry.name }}</span>
          <span>{{ stopwatch(entry.seconds) }}</span>
        </li>
        <li v-for="slot in rows.open" :key="`open-${slot}`" class="arcade-row arcade-open">
          <span>--</span>
          <span>Your name here</span>
          <span>-:--.--</span>
        </li>
      </ol>
      <div class="flex flex-wrap items-center gap-x-6 gap-y-3">
        <a
          :href="playUrl(board.game)"
          class="action-primary action-big gap-2"
          rel="noopener noreferrer"
          target="_blank"
          @click="track('play-click', { game: board.game, source: 'how-it-works' })"
        >
          <Gamepad2 aria-hidden="true" class="h-5 w-5" />
          Press START
        </a>
        <ShareButton
          v-if="rows.record"
          :title="`My record on ${board.title}`"
          :url="recordShareUrl(board.game)"
          @shared="track('share-click', { game: board.game })"
        />
      </div>
    </div>
  </section>
</template>
