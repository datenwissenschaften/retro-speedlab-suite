<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { countLabel } from '@shared/naming'
import { AI_COLOR, HUMAN_COLOR, frameSeconds } from '@/mining/mining'
import type { LevelComparison } from '@/mining/types'
import { stopwatch } from '@shared/runtime'

const props = defineProps<{ splits: LevelComparison[]; median: boolean; title: string; text: string }>()

const WIDTH = 720
const LABEL = 120
const VALUE = 90
const BAR = 12
const GAP = 2
const ROW = BAR * 2 + GAP + 16
const RADIUS = 4

const levelName = (split: LevelComparison) => (split.level === null ? `Level ${split.level_index + 1}` : split.level)
const humanLabel = computed(() => (props.median ? 'Median human' : 'Best human'))
const humanFrames = (split: LevelComparison) => (props.median ? split.human_median_frames : split.human_best_frames)
const most = computed(() =>
  Math.max(
    1,
    ...props.splits.flatMap((split) => [split.ai_frames, humanFrames(split)]).filter((value) => value !== null),
  ),
)
const length = (frames: number) => Math.max(1, (frames / most.value) * (WIDTH - LABEL - VALUE))
const height = computed(() => props.splits.length * ROW)
const path = (y: number, frames: number) => {
  const width = length(frames)
  const radius = Math.min(RADIUS, width)
  return `M ${LABEL} ${y} H ${LABEL + width - radius} Q ${LABEL + width} ${y} ${LABEL + width} ${y + radius} V ${y + BAR - radius} Q ${LABEL + width} ${y + BAR} ${LABEL + width - radius} ${y + BAR} H ${LABEL} Z`
}
const bars = computed(() =>
  props.splits.map((split, index) => ({
    split,
    name: levelName(split),
    top: index * ROW + 8,
    rows: [
      { side: 'ai', label: 'The AI', color: AI_COLOR, frames: split.ai_frames },
      { side: 'human', label: humanLabel.value, color: HUMAN_COLOR, frames: humanFrames(split) },
    ],
  })),
)

const hovered = ref<{ split: LevelComparison; y: number } | null>(null)
const clock = (frames: number | null) => (frames === null ? '—' : stopwatch(frameSeconds(frames)))
const columns = computed(() =>
  props.median
    ? ['Level', 'The AI', 'Median human', 'Humans']
    : ['Level', 'The AI', 'Best human', 'Median human', 'Humans'],
)
const tableRows = computed(() =>
  props.splits.map((split) =>
    props.median
      ? [levelName(split), clock(split.ai_frames), clock(split.human_median_frames), split.humans]
      : [
          levelName(split),
          clock(split.ai_frames),
          clock(split.human_best_frames),
          clock(split.human_median_frames),
          split.humans,
        ],
  ),
)
</script>

<template>
  <ChartFrame :columns="columns" :rows="tableRows" :text="text" :title="title">
    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-text-secondary">
      <span class="flex items-center gap-2">
        <span :style="{ background: AI_COLOR }" aria-hidden="true" class="inline-block h-3 w-3" />The AI
      </span>
      <span class="flex items-center gap-2">
        <span :style="{ background: HUMAN_COLOR }" aria-hidden="true" class="inline-block h-3 w-3" />{{ humanLabel }}
      </span>
    </div>
    <div class="relative" @mouseleave="hovered = null">
      <svg
        :viewBox="`0 0 ${WIDTH} ${height}`"
        :aria-label="`Frames per level, the AI against the ${humanLabel.toLowerCase()}`"
        class="w-full"
        role="img"
      >
        <g
          v-for="bar in bars"
          :key="bar.split.level_index"
          class="cursor-pointer outline-none"
          tabindex="0"
          @blur="hovered = null"
          @focus="hovered = { split: bar.split, y: bar.top }"
          @mouseenter="hovered = { split: bar.split, y: bar.top }"
        >
          <rect :height="ROW" :width="WIDTH" :y="bar.top - 8" fill="transparent" x="0" />
          <text :x="LABEL - 10" :y="bar.top + BAR + 4" class="chart-label" text-anchor="end">{{ bar.name }}</text>
          <template v-for="(row, place) in bar.rows" :key="row.side">
            <path v-if="row.frames !== null" :d="path(bar.top + place * (BAR + GAP), row.frames)" :fill="row.color" />
            <text
              v-if="row.frames !== null"
              :x="LABEL + length(row.frames) + 6"
              :y="bar.top + place * (BAR + GAP) + BAR - 2"
              class="chart-value"
            >
              {{ stopwatch(frameSeconds(row.frames)) }}
            </text>
          </template>
        </g>
      </svg>
      <div
        v-if="hovered"
        :style="{ left: `${((LABEL + 80) / WIDTH) * 100}%`, top: `${((hovered.y + ROW) / height) * 100}%` }"
        class="chart-tooltip"
      >
        <p class="font-bold text-text-primary">{{ levelName(hovered.split) }}</p>
        <p v-if="hovered.split.ai_frames !== null">The AI {{ countLabel(hovered.split.ai_frames) }} frames</p>
        <p v-if="hovered.split.human_best_frames !== null">
          Best human {{ countLabel(hovered.split.human_best_frames) }} frames
        </p>
        <p v-if="hovered.split.human_median_frames !== null">
          Median of {{ hovered.split.humans }} {{ hovered.split.humans === 1 ? 'human' : 'humans' }}
          {{ countLabel(hovered.split.human_median_frames) }} frames
        </p>
      </div>
    </div>
  </ChartFrame>
</template>
