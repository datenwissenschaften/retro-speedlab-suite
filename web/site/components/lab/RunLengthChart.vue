<script lang="ts" setup>
import { computed, ref } from 'vue'
import { localDay, localTime, stampDate } from '@shared/time'
import type { LabRunSummary } from '@shared/types'
import { stopwatch } from '@shared/runtime'

const props = defineProps<{ history: { at: string; seconds: number }[]; runs: LabRunSummary[] }>()

const WIDTH = 720
const HEIGHT = 240
const PAD = { top: 14, right: 12, bottom: 30, left: 56 }
const GRID_LINES = 4
const MARK = 6

const points = computed(() => props.history.map((point) => ({ time: Date.parse(point.at), seconds: point.seconds })))
const start = computed(() => Math.min(...points.value.map((point) => point.time)))
const end = computed(() => Math.max(start.value + 1, ...points.value.map((point) => point.time)))
const most = computed(() => Math.max(1, ...points.value.map((point) => point.seconds)))
const plotWidth = WIDTH - PAD.left - PAD.right
const plotHeight = HEIGHT - PAD.top - PAD.bottom
const x = (time: number) => PAD.left + ((time - start.value) / (end.value - start.value)) * plotWidth
const y = (seconds: number) => PAD.top + plotHeight - (seconds / most.value) * plotHeight

const path = computed(() =>
  points.value
    .map((point, index) =>
      index === 0 ? `M ${x(point.time)} ${y(point.seconds)}` : `H ${x(point.time)} V ${y(point.seconds)}`,
    )
    .join(' '),
)
const shipped = computed(() =>
  props.runs
    .filter((run) => run.outcome === 'deployed')
    .map((run) => stampDate(run.stamp).getTime())
    .filter((time) => time >= start.value && time <= end.value),
)
const grid = computed(() =>
  Array.from({ length: GRID_LINES + 1 }, (_, step) => (most.value * step) / GRID_LINES).map((seconds) => ({
    seconds,
    y: y(seconds),
  })),
)
const day = (time: number) => localDay(new Date(time))

const hovered = ref<number | null>(null)
const nearest = (event: MouseEvent) => {
  const box = (event.currentTarget as SVGElement).getBoundingClientRect()
  const time =
    start.value +
    ((((event.clientX - box.left) / box.width) * WIDTH - PAD.left) / plotWidth) * (end.value - start.value)
  const before = points.value.filter((point) => point.time <= time)
  hovered.value = before.length ? points.value.indexOf(before[before.length - 1]) : 0
}
const tooltipLeft = computed(() => (hovered.value === null ? 0 : (x(points.value[hovered.value].time) / WIDTH) * 100))
</script>

<template>
  <figure class="space-y-3">
    <figcaption class="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-text-secondary">
      <span class="flex items-center gap-2"
        ><span class="run-line-swatch" aria-hidden="true" />Length of the proven run</span
      >
      <span v-if="shipped.length" class="flex items-center gap-2"
        ><span class="outcome-swatch outcome-deployed" aria-hidden="true" />Lab shipped code</span
      >
    </figcaption>
    <div class="overflow-x-auto">
      <div class="relative min-w-[640px]" @mouseleave="hovered = null">
        <svg
          :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
          :aria-label="
            shipped.length
              ? 'Length of the proven run over time, with the moments the lab shipped code'
              : 'Length of the proven run over time'
          "
          class="w-full"
          role="img"
          @mousemove="nearest"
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
            <text :x="PAD.left" :y="HEIGHT - 8">{{ day(start) }}</text>
            <text :x="WIDTH - PAD.right" :y="HEIGHT - 8" text-anchor="end">{{ day(end) }}</text>
          </g>
          <rect
            v-for="time in shipped"
            :key="time"
            :height="MARK"
            :width="2"
            :x="x(time) - 1"
            :y="PAD.top + plotHeight - MARK"
            class="outcome-deployed"
          />
          <path :d="path" class="run-line" pathLength="1" />
          <g v-if="hovered !== null">
            <line
              :x1="x(points[hovered].time)"
              :x2="x(points[hovered].time)"
              :y1="PAD.top"
              :y2="PAD.top + plotHeight"
              class="run-crosshair"
            />
            <circle :cx="x(points[hovered].time)" :cy="y(points[hovered].seconds)" class="run-dot" r="5" />
          </g>
        </svg>
        <div v-if="hovered !== null" :style="{ left: `${tooltipLeft}%` }" class="chart-tooltip">
          <p class="font-bold text-text-primary">{{ stopwatch(points[hovered].seconds) }}</p>
          <p>{{ localTime(new Date(points[hovered].time)) }}</p>
        </div>
      </div>
    </div>
  </figure>
</template>
