<script setup lang="ts">
import BoardRows from './BoardRows.vue'
import { shownEntries } from './highscore'
import type { RaceHour } from '@shared/highscores'
import { raceLine, raceTitle } from './raceHour'

defineProps<{ race: RaceHour }>()
</script>

<template>
  <section class="panel race-panel" aria-label="Race hour">
    <span class="panel-title">{{ raceTitle(race) }}</span>
    <BoardRows v-if="race.live" :entries="shownEntries(race.board)" />
    <p class="challenge-line">{{ raceLine(race) }}</p>
  </section>
</template>
