<script setup lang="ts">
import { computed } from 'vue'
import TweenNumber from '@shared/TweenNumber.vue'
import { plural, words } from '@shared/naming'
import { stopwatch } from '@shared/runtime'
import { levelRows, levelsBeaten, searchedState } from '@shared/speedrun'
import { savedLine, visibleRows } from './speedrun'
import type { Speedrun } from '@shared/types'

const props = defineProps<{
  speedrun: Speedrun | null
  game: string
  playhead: { seconds: number; state: string; part: string } | null
  searching: boolean
  count: number
  fresh: boolean
  beaten: string | null
}>()

const rows = computed(() => {
  if (!props.speedrun) return []
  const searched = props.searching ? searchedState(props.speedrun) : null
  const state = props.playhead ? props.playhead.state : searched
  return visibleRows(levelRows(props.speedrun, state), props.count)
})
const practising = computed(() => rows.value.some((row) => row.time === null && row.practice !== null))
const timerLabel = computed(() => {
  const run = props.speedrun
  if (!run) return ''
  return run.won ? 'Full run' : `Furthest · ${levelsBeaten(run)} ${plural(run.levels.length, 'level')}`
})
</script>

<template>
  <section class="panel splits-panel">
    <header class="brand">
      <img class="brand-logo" src="/images/branding/logo-192.png" alt="" />
      <span class="brand-words">
        <strong>RetroSpeedLab</strong>
        <small>AI speedruns its own 8-bit games</small>
        <small v-if="beaten" class="brand-beaten">{{ beaten }}</small>
      </span>
    </header>
    <div class="splits-game">
      <span>{{ speedrun?.game?.title ?? (game ? words(game) : 'No game yet') }}</span>
      <b v-if="fresh" class="splits-category">New</b>
      <b v-if="speedrun?.game?.category" class="splits-category">{{ speedrun.game.category }}</b>
    </div>
    <template v-if="speedrun">
      <div class="splits-timer">
        <TweenNumber :value="speedrun.seconds" :format="stopwatch" />
        <span class="splits-run">
          <small>{{ timerLabel }}</small>
          <small>from power-on</small>
        </span>
      </div>
      <ol class="splits-rows">
        <li class="splits-head"><span>Level</span><span>Progress</span><span>Time</span><span>Split</span></li>
        <li
          v-for="row in rows"
          :key="row.level"
          class="splits-row"
          :class="{ current: row.current, pending: row.time === null && row.practice === null }"
        >
          <span class="splits-name">{{ row.level }}</span>
          <span v-if="row.saved !== null" class="splits-progress saved">{{ savedLine(row.saved) }}</span>
          <span v-else class="splits-progress" :class="{ beaten: row.beaten }" :title="row.progress ?? ''">
            {{ row.beaten ? '✓ beaten' : (row.progress ?? '') }}
          </span>
          <span
            class="splits-time"
            :class="{ practice: row.time === null && row.practice !== null }"
            :title="row.time === null && row.practice !== null ? 'Practised as a single level' : ''"
          >
            {{ stopwatch(row.time ?? row.practice) }}
          </span>
          <span class="splits-split">{{ stopwatch(row.split) }}</span>
        </li>
      </ol>
      <p v-if="practising" class="splits-note">Italic times: practice runs of a single level</p>
    </template>
    <span v-else class="panel-placeholder">The splits appear with the first proven part</span>
  </section>
</template>
