<script lang="ts" setup>
import { Gamepad2 } from 'lucide-vue-next'
import NewBadge from '@/components/games/NewBadge.vue'
import { useVariant } from '@/engagement/useVariant'
import { vViewOnce } from '@/engagement/viewOnce'
import { playUrl } from '@/games/games'
import { aiEntry, humanPlays, rivalry, shownEntries } from '@/highscores/highscores'
import type { Board } from '@shared/highscores'
import ShareButton from '@/share/ShareButton.vue'
import { recordShareUrl } from '@/share/share'
import { stopwatch } from '@shared/runtime'

defineProps<{ boards: Board[]; liveGame: string | null }>()
const emit = defineEmits<{ view: [game: string]; play: [game: string]; share: [game: string] }>()
const LABELS = { current: 'Race the AI', beat: "Beat the AI's time" }
const cta = useVariant('board_cta')

const played = (game: string) => {
  emit('play', game)
  cta.goal('play')
}
</script>

<template>
  <ul v-view-once="cta.view" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
    <li
      v-for="board in boards"
      :key="board.game"
      v-view-once="() => emit('view', board.game)"
      class="panel flex flex-col p-5"
    >
      <p
        v-if="board.game === liveGame"
        class="pixel-type mb-2 flex items-center gap-1.5 text-[8px] uppercase tracking-wider text-secondary"
      >
        <span aria-hidden="true" class="h-1.5 w-1.5 animate-pulse rounded-full bg-secondary" />
        On stream
      </p>
      <p class="flex items-center gap-2">
        <span class="display-type text-lg leading-tight text-text-primary">{{ board.title }}</span>
        <NewBadge :released="board.released" />
      </p>
      <p class="mt-1 text-xs text-text-secondary">v{{ board.version }} · {{ rivalry(board) }}</p>
      <p class="mt-1 text-xs text-text-secondary">{{ humanPlays(board) }}</p>
      <ol class="mt-4 flex-1 space-y-1 text-sm">
        <li
          v-for="entry in shownEntries(board)"
          :key="`${entry.place}-${entry.name}`"
          :class="entry.ai ? 'text-secondary' : 'text-text-primary'"
          class="flex items-baseline gap-3 border-t border-primary/20 pt-1"
        >
          <span class="w-7 text-text-secondary">#{{ entry.place }}</span>
          <span class="min-w-0 flex-1 truncate" :class="{ 'font-bold': entry.ai }">{{ entry.name }}</span>
          <span class="font-bold tabular-nums">{{ stopwatch(entry.seconds) }}</span>
        </li>
        <li v-if="board.entries.length === 0" class="border-t border-primary/20 pt-1 text-text-secondary">
          No time on the board yet
        </li>
      </ol>
      <div class="mt-4 flex flex-wrap gap-x-6">
        <a
          :href="cta.link(playUrl(board.game))"
          class="inline-flex min-h-11 items-center gap-2 text-sm font-bold text-secondary no-underline hover:underline"
          rel="noopener noreferrer"
          target="_blank"
          @click="played(board.game)"
        >
          <Gamepad2 aria-hidden="true" class="h-4 w-4" />
          {{ LABELS[cta.variant.value] }}
        </a>
        <ShareButton
          v-if="aiEntry(board)"
          :title="`The AI's record on ${board.title}`"
          :url="recordShareUrl(board.game)"
          @shared="emit('share', board.game)"
        />
      </div>
    </li>
  </ul>
</template>
