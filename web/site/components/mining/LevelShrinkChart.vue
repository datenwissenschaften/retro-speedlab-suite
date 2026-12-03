<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { countLabel } from '@shared/naming'
import { AI_COLOR, FIRST_COLOR, FRAME_RATE, frameSeconds, niceTicks, shrinkRows } from '@/mining/mining'
import type { LevelPoint } from '@/mining/types'
import { stopwatch } from '@shared/runtime'
import { localTime } from '@shared/time'

const props = defineProps<{ history: LevelPoint[] }>()

const WIDTH = 720
const LABEL = 120
const RIGHT = 150
const ROW = 32
const AXIS = 24
const DOT = 5
const TICKS = 4

const rows = computed(() => shrinkRows(props.history))
const most = computed(() => Math.max(1, ...rows.value.map((row) => Math.max(row.first, row.now))))
const height = computed(() => rows.value.length * ROW + AXIS)
const x = (frames: number) => LABEL + (frames / most.value) * (WIDTH - LABEL - RIGHT)
const y = (index: number) => index * ROW + ROW / 2
const ticks = computed(() => niceTicks(0, frameSeconds(most.value), TICKS).map((seconds) => seconds * FRAME_RATE))

const hovered = ref<{ level: string; at: string; frames: number; first: number; index: number } | null>(null)
const tableRows = computed(() =>
  rows.value.map((row) => [
    row.level,
    stopwatch(frameSeconds(row.first)),
    stopwatch(frameSeconds(row.now)),
    countLabel(row.first - row.now),
    row.steps.length,
  ]),
)
</script>

<template>
  <ChartFrame
    :columns="['Level', 'First clear', 'Record now', 'Frames trimmed', 'Reported changes']"
    :rows="tableRows"
    text="Each level's time when the search first cleared it, and every change of it in the won runs the search reported since, down to the record now."
    title="How each level shrank"
  >
    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-text-secondary">
      <span class="flex items-center gap-2">
        <svg aria-hidden="true" height="12" width="12">
          <circle :stroke="FIRST_COLOR" cx="6" cy="6" fill="none" r="5" stroke-width="1.5" />
        </svg>
        First clear
      </span>
      <span class="flex items-center gap-2">
        <svg aria-hidden="true" height="12" width="12"><circle :fill="AI_COLOR" cx="6" cy="6" r="5" /></svg>
        Record, and each reported change
      </span>
    </div>
    <div class="relative" @mouseleave="hovered = null">
      <svg
        :viewBox="`0 0 ${WIDTH} ${height}`"
        aria-label="Frames per level, first clear to record"
        class="w-full"
        role="img"
      >
        <g class="chart-grid">
          <line v-for="tick in ticks" :key="tick" :x1="x(tick)" :x2="x(tick)" :y1="0" :y2="height - AXIS" />
          <text v-for="tick in ticks" :key="`t${tick}`" :x="x(tick)" :y="height - 6" text-anchor="middle">
            {{ stopwatch(frameSeconds(tick)) }}
          </text>
        </g>
        <g v-for="(row, index) in rows" :key="row.level">
          <text :x="LABEL - 10" :y="y(index) + 4" class="chart-label" text-anchor="end">{{ row.level }}</text>
          <line :stroke="AI_COLOR" :x1="x(row.now)" :x2="x(row.first)" :y1="y(index)" :y2="y(index)" stroke-width="2" />
          <circle :cx="x(row.first)" :cy="y(index)" :r="DOT + 3" :stroke="FIRST_COLOR" fill="none" stroke-width="2" />
          <circle
            v-for="step in row.steps"
            :key="step.at"
            :cx="x(step.frames)"
            :cy="y(index)"
            :fill="AI_COLOR"
            :r="DOT"
            class="chart-dot cursor-pointer outline-none"
            tabindex="0"
            @blur="hovered = null"
            @focus="hovered = { level: row.level, at: step.at, frames: step.frames, first: row.first, index }"
            @mouseenter="hovered = { level: row.level, at: step.at, frames: step.frames, first: row.first, index }"
          />
          <text :x="Math.max(x(row.first), x(row.now)) + 12" :y="y(index) + 4" class="chart-value">
            {{ row.first > row.now ? `−${frameSeconds(row.first - row.now).toFixed(2)} s` : 'as first cleared' }}
          </text>
        </g>
      </svg>
      <div
        v-if="hovered"
        :style="{
          left: `${(x(hovered.frames) / WIDTH) * 100}%`,
          top: `${((y(hovered.index) + ROW / 2) / height) * 100}%`,
        }"
        class="chart-tooltip"
      >
        <p class="font-bold text-text-primary">{{ stopwatch(frameSeconds(hovered.frames)) }}</p>
        <p>{{ hovered.level }} · {{ countLabel(hovered.frames) }} frames</p>
        <p>first clear {{ stopwatch(frameSeconds(hovered.first)) }}</p>
        <p>reported {{ localTime(new Date(hovered.at)) }}</p>
      </div>
    </div>
  </ChartFrame>
</template>
