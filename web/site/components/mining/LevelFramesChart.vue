<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { countLabel, percentLabel } from '@shared/naming'
import { AI_COLOR, frameSeconds, levelRows } from '@/mining/mining'
import type { LevelSegment } from '@/mining/types'
import { stopwatch } from '@shared/runtime'

const props = defineProps<{ segments: LevelSegment[]; costliest: string }>()

const WIDTH = 720
const LABEL = 120
const VALUE = 150
const ROW = 30
const BAR = 18
const GAP = 2
const RADIUS = 4

const rows = computed(() => levelRows(props.segments))
const most = computed(() => Math.max(1, ...rows.value.map((row) => row.frames)))
const height = computed(() => rows.value.length * ROW)
const scale = (frames: number) => (frames / most.value) * (WIDTH - LABEL - VALUE)

const bars = computed(() =>
  rows.value.map((row, index) => {
    let start = LABEL
    const pieces = row.pieces.map((piece, order) => {
      const width = Math.max(1, scale(piece.frames) - (order + 1 < row.pieces.length ? GAP : 0))
      const drawn = { piece, x: start, width, last: order + 1 === row.pieces.length }
      start += scale(piece.frames)
      return drawn
    })
    return { row, y: index * ROW + (ROW - BAR) / 2, pieces, end: start }
  }),
)

const path = (x: number, y: number, width: number, rounded: boolean) => {
  const radius = rounded ? Math.min(RADIUS, width) : 0
  return `M ${x} ${y} H ${x + width - radius} Q ${x + width} ${y} ${x + width} ${y + radius} V ${y + BAR - radius} Q ${x + width} ${y + BAR} ${x + width - radius} ${y + BAR} H ${x} Z`
}

const hovered = ref<{ piece: LevelSegment; x: number; y: number } | null>(null)
const tableRows = computed(() =>
  rows.value.map((row) => [
    row.level,
    row.pieces.length,
    countLabel(row.frames),
    stopwatch(frameSeconds(row.frames)),
    percentLabel(row.share),
  ]),
)
</script>

<template>
  <ChartFrame
    :columns="['Level', 'Pieces', 'Frames', 'Time', 'Share of the run']"
    :rows="tableRows"
    text="Every frame of the record, counted per level. A gap splits a level into the pieces the search found."
    title="Where the time goes"
  >
    <div class="relative" @mouseleave="hovered = null">
      <svg :viewBox="`0 0 ${WIDTH} ${height}`" aria-label="Frames per level of the record" class="w-full" role="img">
        <g v-for="bar in bars" :key="bar.row.level">
          <text :x="LABEL - 10" :y="bar.y + BAR / 2 + 4" class="chart-label" text-anchor="end">
            {{ bar.row.level }}
          </text>
          <path
            v-for="drawn in bar.pieces"
            :key="drawn.piece.segment"
            :aria-label="`${bar.row.level}, piece ${drawn.piece.segment}: ${drawn.piece.frames} frames`"
            :d="path(drawn.x, bar.y, drawn.width, drawn.last)"
            :fill="AI_COLOR"
            :opacity="hovered && hovered.piece.segment !== drawn.piece.segment ? 0.55 : 1"
            class="cursor-pointer outline-none"
            tabindex="0"
            @blur="hovered = null"
            @focus="hovered = { piece: drawn.piece, x: drawn.x + drawn.width / 2, y: bar.y }"
            @mouseenter="hovered = { piece: drawn.piece, x: drawn.x + drawn.width / 2, y: bar.y }"
          />
          <text :x="bar.end + 8" :y="bar.y + BAR / 2 + 4" class="chart-value">
            {{ stopwatch(frameSeconds(bar.row.frames)) }} · {{ percentLabel(bar.row.share) }}
            <tspan v-if="bar.row.level === costliest" class="chart-callout">costliest</tspan>
          </text>
        </g>
      </svg>
      <div
        v-if="hovered"
        :style="{ left: `${(hovered.x / WIDTH) * 100}%`, top: `${((hovered.y + ROW) / height) * 100}%` }"
        class="chart-tooltip"
      >
        <p class="font-bold text-text-primary">{{ countLabel(hovered.piece.frames) }} frames</p>
        <p>{{ hovered.piece.level }} · piece {{ hovered.piece.segment }}</p>
        <p>{{ hovered.piece.entered }} → {{ hovered.piece.won ? 'won' : hovered.piece.reached }}</p>
        <p>
          frames {{ countLabel(hovered.piece.first_frame + 1) }}–{{
            countLabel(hovered.piece.first_frame + hovered.piece.frames)
          }}
        </p>
      </div>
    </div>
  </ChartFrame>
</template>
