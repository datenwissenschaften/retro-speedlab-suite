<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { type Challenge } from '@shared/highscores'
import { challengeLine, fetchChallenge } from './challenge'

const CHALLENGE_MS = 60_000

const challenge = ref<Challenge | null>(null)
let timer: number | undefined

const load = async () => {
  try {
    challenge.value = await fetchChallenge()
  } catch (error) {
    console.error(error)
  }
}

onMounted(() => {
  load()
  timer = window.setInterval(load, CHALLENGE_MS)
})
onBeforeUnmount(() => window.clearInterval(timer))
</script>

<template>
  <section v-if="challenge" class="panel challenge-panel" aria-label="Weekly challenge">
    <span class="panel-title">Weekly challenge · {{ challenge.board.title }}</span>
    <p class="challenge-line">{{ challengeLine(challenge) }}</p>
  </section>
</template>
