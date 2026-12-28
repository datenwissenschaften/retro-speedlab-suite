<script lang="ts" setup>
import { inject } from 'vue'
import { playUrl } from '@/games/games'
import type { GameShown } from './ask'
import { ANSWER_STYLE } from './answerStyle'
import { BOARDS_URL, recordLine } from './hud'

defineProps<{ games: GameShown[] }>()

const style = inject(ANSWER_STYLE)
if (style === undefined) throw new Error('The game cards show only inside the Oracle cabinet')
</script>

<template>
  <ul v-if="games.length > 0" class="huds" aria-label="Games">
    <li v-for="game in games" :key="game.slug" class="hud">
      <span class="name">{{ game.title }}</span>
      <span class="stat">{{ recordLine(game.record_seconds) }}</span>
      <span class="buttons">
        <a
          :href="style.link(playUrl(game.slug))"
          class="card play"
          rel="noopener"
          target="_blank"
          @click="style.goal('play')"
        >
          Play it<span class="sr-only">: {{ game.title }}</span>
        </a>
        <a :href="BOARDS_URL" class="card" rel="noopener" target="_blank">
          See the board<span class="sr-only">: {{ game.title }}</span>
        </a>
      </span>
    </li>
  </ul>
</template>

<style scoped src="./cards.css"></style>
