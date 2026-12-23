<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { type Board } from '@shared/highscores'
import BoardRows from './BoardRows.vue'
import { fetchBoard, hasHumanTime, invitation, shownEntries } from './highscore'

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
    <BoardRows v-if="board" :entries="shownEntries(board)" />
    <p class="highscore-invite" :class="{ empty: !hasHumanTime(board) }">{{ invitation(board) }}</p>
  </section>
</template>
