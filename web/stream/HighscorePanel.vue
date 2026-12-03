<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { type Board } from '@shared/highscores'
import { fetchBoard, hasHumanTime, invitation, shownEntries } from './highscore'
import { stopwatch } from '@shared/runtime'

const BOARD_MS = 60_000

const props = defineProps<{ game: string }>()
const board = ref<Board | null>(null)
let timer: number | undefined

const load = async () => {
  if (!props.game) {
    board.value = null
    return
  }
  try {
    board.value = await fetchBoard(props.game)
  } catch {
    board.value = null
  }
}

watch(() => props.game, load)
onMounted(() => {
  load()
  timer = window.setInterval(load, BOARD_MS)
})
onBeforeUnmount(() => window.clearInterval(timer))
</script>

<template>
  <section class="panel highscore-panel" aria-label="Highscore">
    <span class="panel-title">Highscore · humans vs AI</span>
    <ol v-if="board" class="highscore-rows">
      <li v-for="entry in shownEntries(board)" :key="entry.place" class="highscore-row" :class="{ ai: entry.ai }">
        <span class="highscore-place">#{{ entry.place }}</span>
        <span class="highscore-name">{{ entry.name }}</span>
        <b v-if="entry.ai" class="highscore-tag">AI</b>
        <span class="highscore-time">{{ stopwatch(entry.seconds) }}</span>
      </li>
    </ol>
    <p class="highscore-invite" :class="{ empty: !hasHumanTime(board) }">{{ invitation(board) }}</p>
  </section>
</template>
