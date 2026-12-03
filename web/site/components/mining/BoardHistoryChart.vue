<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { AI_COLOR, HUMAN_COLOR, frameSeconds, niceTicks, onBoard, sideSeries } from '@/mining/mining'
import type { BoardPoint } from '@/mining/types'
import { stopwatch } from '@shared/runtime'
import { localDay, localTime } from '@shared/time'

const props = defineProps<{ points: BoardPoint[]; version: string }>()

const WIDTH = 720
const HEIGHT = 240
const PAD = { top: 14, right: 110, bottom: 30, left: 64 }
const GRID_LINES = 4
const DOT = 4

const series = computed(() =>
  [
    { side: 'ai' as const, name: 'The AI', color: AI_COLOR, points: sideSeries(props.points, 'ai', props.version) },
    {
      side: 'human' as const,
      name: 'Best human',
      color: HUMAN_COLOR,
      points: sideSeries(props.points, 'human', props.version),
    },
  ].filter((line) => line.points.length > 0),
)
const all = computed(() => series.value.flatMap((line) => line.points))
const now = Date.now()
const start = computed(() => Math.min(...all.value.map((point) => point.time)))
const end = computed(() => Math.max(start.value + 1, now))
const MARGIN = 0.05
const LABEL_SPACE = 16
const span = computed(() => {
  const times = all.value.map((point) => point.seconds)
  return niceTicks(Math.min(...times) * (1 - MARGIN), Math.max(...times) * (1 + MARGIN), GRID_LINES)
})
const most = computed(() => span.value[span.value.length - 1])
const least = computed(() => span.value[0])
const plotWidth = WIDTH - PAD.left - PAD.right
const plotHeight = HEIGHT - PAD.top - PAD.bottom
const x = (time: number) => PAD.left + ((time - start.value) / (end.value - start.value)) * plotWidth
const y = (seconds: number) =>
  PAD.top + plotHeight - ((seconds - least.value) / Math.max(1, most.value - least.value)) * plotHeight
const path = (points: { time: number; seconds: number }[]) =>
  points
    .map((point, index) =>
      index === 0 ? `M ${x(point.time)} ${y(point.seconds)}` : `H ${x(point.time)} V ${y(point.seconds)}`,
    )
    .join(' ') + ` H ${x(end.value)}`
const ends = computed(() => series.value.map((line) => y(line.points[line.points.length - 1].seconds)))
const labelled = computed(() => ends.value.length < 2 || Math.abs(ends.value[0] - ends.value[1]) >= LABEL_SPACE)
const grid = computed(() => span.value.map((seconds) => ({ seconds, y: y(seconds) })))

const hovered = ref<number | null>(null)
const pointer = (event: MouseEvent) => {
  const box = (event.currentTarget as SVGElement).getBoundingClientRect()
  const time =
    start.value +
    ((((event.clientX - box.left) / box.width) * WIDTH - PAD.left) / plotWidth) * (end.value - start.value)
  hovered.value = Math.min(end.value, Math.max(start.value, time))
}
const holding = (points: { time: number; seconds: number; holder: string }[], time: number) => {
  const before = points.filter((point) => point.time <= time)
  return before.length ? before[before.length - 1] : null
}
const readout = computed(() =>
  hovered.value === null
    ? []
    : series.value.map((line) => ({ line, point: holding(line.points, hovered.value as number) })),
)
const tableRows = computed(() =>
  [...props.points]
    .filter((point) => onBoard(point, props.version))
    .sort((one, other) => Date.parse(one.at) - Date.parse(other.at))
    .map((point) => [
      localTime(new Date(point.at)),
      point.side === 'ai' ? 'AI' : 'Human',
      point.holder,
      stopwatch(frameSeconds(point.frames)),
    ]),
)
</script>

<template>
  <ChartFrame
    :columns="['When', 'Side', 'Holder', 'Best time']"
    :rows="tableRows"
    text="The best time on the board after every improvement: the AI's record as the search reported it, and the fastest verified human run on this board, which every patch of the version shares."
    title="The board over time"
  >
    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-text-secondary">
      <span v-for="line in series" :key="line.side" class="flex items-center gap-2">
        <span :style="{ borderColor: line.color }" aria-hidden="true" class="inline-block w-5 border-t-2" />
        {{ line.name }}
      </span>
    </div>
    <div class="overflow-x-auto">
      <div class="relative min-w-[560px]" @mouseleave="hovered = null">
        <svg
          :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
          aria-label="Best time on the board over time"
          class="w-full"
          role="img"
          @mousemove="pointer"
        >
          <g class="chart-grid">
            <line
              v-for="line in grid"
              :key="line.seconds"
              :x1="PAD.left"
              :x2="WIDTH - PAD.right"
              :y1="line.y"
              :y2="line.y"
            />
            <text v-for="line in grid" :key="`t${line.seconds}`" :x="PAD.left - 8" :y="line.y + 4" text-anchor="end">
              {{ stopwatch(line.seconds) }}
            </text>
            <text :x="PAD.left" :y="HEIGHT - 8">{{ localDay(new Date(start)) }}</text>
            <text :x="WIDTH - PAD.right" :y="HEIGHT - 8" text-anchor="end">now</text>
          </g>
          <g v-for="line in series" :key="line.side">
            <path :d="path(line.points)" :stroke="line.color" fill="none" stroke-linejoin="round" stroke-width="2" />
            <circle
              v-for="point in line.points"
              :key="point.time"
              :cx="x(point.time)"
              :cy="y(point.seconds)"
              :fill="line.color"
              :r="DOT"
              class="chart-dot"
            />
            <text
              v-if="labelled"
              :x="x(end) + 8"
              :y="y(line.points[line.points.length - 1].seconds) + 4"
              class="chart-value"
            >
              {{ line.name }} {{ stopwatch(line.points[line.points.length - 1].seconds) }}
            </text>
          </g>
          <line
            v-if="hovered !== null"
            :x1="x(hovered)"
            :x2="x(hovered)"
            :y1="PAD.top"
            :y2="PAD.top + plotHeight"
            class="run-crosshair"
          />
        </svg>
        <div v-if="hovered !== null" :style="{ left: `${(x(hovered) / WIDTH) * 100}%` }" class="chart-tooltip">
          <p>{{ localTime(new Date(hovered)) }}</p>
          <p v-for="row in readout" :key="row.line.side" class="flex items-center gap-2">
            <span :style="{ borderColor: row.line.color }" aria-hidden="true" class="inline-block w-3 border-t-2" />
            <span class="font-bold text-text-primary">{{ row.point ? stopwatch(row.point.seconds) : '—' }}</span>
            <span>{{ row.point ? row.point.holder : row.line.name }}</span>
          </p>
        </div>
      </div>
    </div>
  </ChartFrame>
</template>
