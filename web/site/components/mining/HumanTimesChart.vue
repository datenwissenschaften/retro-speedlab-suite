<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { AI_COLOR, HUMAN_COLOR, frameSeconds, niceTicks } from '@/mining/mining'
import type { HumanRun } from '@/mining/types'
import { stopwatch } from '@shared/runtime'

const props = defineProps<{ humans: HumanRun[]; aiFrames: number | null }>()

const WIDTH = 720
const HEIGHT = 120
const PAD = { left: 20, right: 20, top: 24, bottom: 28 }
const LANES = 5
const DOT = 5
const TICKS = 4
const MARGIN = 0.05
const STATUS: Record<HumanRun['status'], string> = {
  verified: 'replayed and verified',
  rejected: 'the replay disagrees',
  unserved: 'its version is no longer served',
  no_inputs: 'no inputs to replay',
  pending: 'not replayed yet',
}

const seconds = computed(() => [
  ...props.humans.map((run) => run.seconds),
  ...(props.aiFrames === null ? [] : [frameSeconds(props.aiFrames)]),
])
const ticks = computed(() =>
  niceTicks(Math.min(...seconds.value) * (1 - MARGIN), Math.max(...seconds.value) * (1 + MARGIN), TICKS),
)
const low = computed(() => ticks.value[0])
const high = computed(() => ticks.value[ticks.value.length - 1])
const x = (value: number) =>
  PAD.left + ((value - low.value) / (high.value - low.value)) * (WIDTH - PAD.left - PAD.right)
const lane = (index: number) => PAD.top + 8 + (index % LANES) * ((HEIGHT - PAD.top - PAD.bottom - 16) / (LANES - 1))

const hovered = ref<{ run: HumanRun; index: number } | null>(null)
const tableRows = computed(() =>
  props.humans.map((run) => [
    `#${run.place}`,
    run.name,
    stopwatch(run.seconds),
    run.gap_frames === null ? '—' : `${run.gap_frames > 0 ? '+' : ''}${frameSeconds(run.gap_frames).toFixed(2)} s`,
    STATUS[run.status],
  ]),
)
</script>

<template>
  <ChartFrame
    :columns="['Place', 'Player', 'Time', 'Against the AI', 'Replay']"
    :rows="tableRows"
    text="Every human time on this board, one dot per player, against the AI's record."
    title="Human times against the AI"
  >
    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-text-secondary">
      <span class="flex items-center gap-2">
        <svg aria-hidden="true" height="12" width="12"><circle :fill="HUMAN_COLOR" cx="6" cy="6" r="5" /></svg>
        A human run
      </span>
      <span v-if="aiFrames !== null" class="flex items-center gap-2">
        <span :style="{ borderColor: AI_COLOR }" aria-hidden="true" class="inline-block h-3 border-l-2" />
        The AI's record
      </span>
    </div>
    <div class="relative" @mouseleave="hovered = null">
      <svg
        :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
        aria-label="Human times against the AI's record"
        class="w-full"
        role="img"
      >
        <g class="chart-grid">
          <line :x1="PAD.left" :x2="WIDTH - PAD.right" :y1="HEIGHT - PAD.bottom" :y2="HEIGHT - PAD.bottom" />
          <text v-for="tick in ticks" :key="tick" :x="x(tick)" :y="HEIGHT - 8" text-anchor="middle">
            {{ stopwatch(tick) }}
          </text>
        </g>
        <g v-if="aiFrames !== null">
          <line
            :stroke="AI_COLOR"
            :x1="x(frameSeconds(aiFrames))"
            :x2="x(frameSeconds(aiFrames))"
            :y1="PAD.top - 8"
            :y2="HEIGHT - PAD.bottom"
            stroke-width="2"
          />
          <text :x="x(frameSeconds(aiFrames)) + 6" :y="PAD.top - 10" class="chart-value">
            AI {{ stopwatch(frameSeconds(aiFrames)) }}
          </text>
        </g>
        <circle
          v-for="(run, index) in humans"
          :key="`${run.name}-${run.frames}`"
          :cx="x(run.seconds)"
          :cy="lane(index)"
          :fill="HUMAN_COLOR"
          :r="DOT"
          class="chart-dot cursor-pointer outline-none"
          tabindex="0"
          @blur="hovered = null"
          @focus="hovered = { run, index }"
          @mouseenter="hovered = { run, index }"
        />
      </svg>
      <div
        v-if="hovered"
        :style="{ left: `${(x(hovered.run.seconds) / WIDTH) * 100}%`, top: `${(lane(hovered.index) / HEIGHT) * 100}%` }"
        class="chart-tooltip"
      >
        <p class="font-bold text-text-primary">{{ stopwatch(hovered.run.seconds) }}</p>
        <p>#{{ hovered.run.place }} {{ hovered.run.name }}</p>
        <p>{{ STATUS[hovered.run.status] }}</p>
      </div>
    </div>
  </ChartFrame>
</template>
