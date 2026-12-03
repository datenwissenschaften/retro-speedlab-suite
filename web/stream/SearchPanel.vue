<script setup lang="ts">
import TweenNumber from '@shared/TweenNumber.vue'
import { compactNumber, countdown, roundProgress, wholeNumber } from './liveSearch'
import { counted, words } from '@shared/naming'
import { stopwatch } from '@shared/runtime'
import { levelBest } from './speedrun'
import type { Speedrun } from '@shared/types'

defineProps<{ speedrun: Speedrun | null; now: Date }>()

const frameCount = (value: number) => `${wholeNumber(value)} f`
</script>

<template>
  <section class="panel search-panel">
    <span class="panel-title"><i class="live-dot"></i>Right now</span>
    <template v-if="speedrun?.search">
      <div class="search-state">
        <Transition name="fade" mode="out-in">
          <strong :key="speedrun.search.state">{{ words(speedrun.search.state) }}</strong>
        </Transition>
        <span class="tabular"
          >{{
            speedrun.search.beat === null
              ? `Round ${speedrun.search.round}/${speedrun.search.rounds}`
              : `Shortening · under ${counted(speedrun.search.beat, 'frame')}`
          }}
          · {{ countdown(speedrun.search, now) }}</span
        >
      </div>
      <div class="search-bar">
        <i :style="{ transform: `scaleX(${roundProgress(speedrun.search, now)})` }"></i>
      </div>
      <dl class="search-stats">
        <div>
          <dt>Places</dt>
          <dd><TweenNumber :value="speedrun.search.cells" :format="wholeNumber" /></dd>
        </div>
        <div>
          <dt>Frames</dt>
          <dd><TweenNumber :value="speedrun.search.frames" :format="compactNumber" /></dd>
        </div>
        <div>
          <dt>To the goal</dt>
          <dd :class="{ gain: speedrun.search.closest != null }">
            <TweenNumber v-if="speedrun.search.closest != null" :value="speedrun.search.closest" :format="frameCount" />
            <template v-else>—</template>
          </dd>
        </div>
        <div>
          <dt>Best</dt>
          <dd>{{ stopwatch(levelBest(speedrun, speedrun.search.state)) }}</dd>
        </div>
      </dl>
    </template>
    <div v-else-if="speedrun" class="search-state">
      <strong>Between rounds</strong>
      <span>Lining up the next part</span>
    </div>
    <div v-else class="search-state">
      <strong>No live run</strong>
      <span>The next game is in development</span>
    </div>
  </section>
</template>
