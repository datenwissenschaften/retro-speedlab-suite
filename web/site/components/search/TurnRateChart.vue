<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { countLabel } from '@shared/naming'
import { armOf, usedArms, valueTicks } from '@/search/search'
import type { SearchTurn } from '@/search/types'
import { stopwatch } from '@shared/runtime'
import { localDay, localTime } from '@shared/time'

const props = defineProps<{ turns: SearchTurn[] }>()

const WIDTH = 720
const HEIGHT = 240
const PAD = { top: 14, right: 12, bottom: 30, left: 56 }
const GRID_LINES = 4
const GAP = 2
const RADIUS = 4
const STAGGER_MS = 12

const plotWidth = WIDTH - PAD.left - PAD.right
const plotHeight = HEIGHT - PAD.top - PAD.bottom
const slot = computed(() => plotWidth / props.turns.length)
const ticks = computed(() =>
  valueTicks(0, Math.max(1, ...props.turns.map((turn) => turn.frames_saved_per_hour)), GRID_LINES),
)
const most = computed(() => ticks.value[ticks.value.length - 1])
const y = (rate: number) => PAD.top + plotHeight - (rate / most.value) * plotHeight
const grid = computed(() => ticks.value.map((rate) => ({ rate, y: y(rate) })))
const bar = (rate: number, index: number) => {
  const left = PAD.left + index * slot.value + GAP / 2
  const width = Math.max(1, slot.value - GAP)
  const top = y(rate)
  const bottom = PAD.top + plotHeight
  const radius = Math.min(RADIUS, width / 2, bottom - top)
  return `M ${left} ${bottom} V ${top + radius} Q ${left} ${top} ${left + radius} ${top} H ${left + width - radius} Q ${left + width} ${top} ${left + width} ${top + radius} V ${bottom} Z`
}
const arms = computed(() => usedArms(props.turns))
const first = computed(() => localDay(new Date(props.turns[0].started_at)))
const last = computed(() => localDay(new Date(props.turns[props.turns.length - 1].started_at)))

const hovered = ref<number | null>(null)
const tooltipLeft = computed(() =>
  hovered.value === null ? 0 : ((PAD.left + (hovered.value + 0.5) * slot.value) / WIDTH) * 100,
)
const tableRows = computed(() =>
  [...props.turns]
    .reverse()
    .map((turn) => [
      localTime(new Date(turn.started_at)),
      armOf(turn.arm).name,
      countLabel(Math.round(turn.frames_saved_per_hour)),
      turn.attempts_per_second === null ? '—' : turn.attempts_per_second.toFixed(1),
      countLabel(turn.new_records),
      turn.best_seconds === null ? '—' : stopwatch(turn.best_seconds),
    ]),
)
</script>

<template>
  <ChartFrame
    :columns="['Turn started', 'Split', 'Frames saved per hour', 'Attempts per second', 'Records', 'Best time']"
    :rows="tableRows"
    text="Every search turn of this game, oldest first. Most turns split the workers the way the bandit learned; some keep the static split so the two can be compared."
    title="Frames saved per hour, turn by turn"
  >
    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-text-secondary">
      <span v-for="item in arms" :key="item.arm" class="flex items-center gap-2">
        <span :style="{ background: item.color }" aria-hidden="true" class="inline-block h-3 w-3 rounded-sm" />
        {{ item.name }}
      </span>
    </div>
    <div class="overflow-x-auto">
      <div class="relative min-w-[560px]" @mouseleave="hovered = null">
        <svg
          :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
          aria-label="Frames saved per hour in each search turn, coloured by how the workers were split"
          class="w-full"
          role="img"
        >
          <g class="chart-grid">
            <line
              v-for="line in grid"
              :key="line.rate"
              :x1="PAD.left"
              :x2="WIDTH - PAD.right"
              :y1="line.y"
              :y2="line.y"
            />
            <text v-for="line in grid" :key="`t${line.rate}`" :x="PAD.left - 8" :y="line.y + 4" text-anchor="end">
              {{ countLabel(Math.round(line.rate)) }}
            </text>
            <text :x="PAD.left" :y="HEIGHT - 8">{{ first }}</text>
            <text :x="WIDTH - PAD.right" :y="HEIGHT - 8" text-anchor="end">{{ last }}</text>
          </g>
          <g
            v-for="(turn, index) in turns"
            :key="turn.turn"
            class="cursor-pointer outline-none"
            tabindex="0"
            @blur="hovered = null"
            @focus="hovered = index"
            @mouseenter="hovered = index"
          >
            <rect :height="plotHeight" :width="slot" :x="PAD.left + index * slot" :y="PAD.top" fill="transparent" />
            <path
              :d="bar(turn.frames_saved_per_hour, index)"
              :fill="armOf(turn.arm).color"
              :opacity="hovered === null || hovered === index ? 1 : 0.45"
              :style="{ animationDelay: `${index * STAGGER_MS}ms` }"
              class="search-bar"
            />
          </g>
        </svg>
        <div v-if="hovered !== null" :style="{ left: `${tooltipLeft}%` }" class="chart-tooltip">
          <p class="font-bold text-text-primary">
            {{ countLabel(Math.round(turns[hovered].frames_saved_per_hour)) }} frames saved per hour
          </p>
          <p>{{ localTime(new Date(turns[hovered].started_at)) }} · {{ armOf(turns[hovered].arm).name }}</p>
          <p>
            {{ turns[hovered].running ? 'Running' : `${turns[hovered].minutes} minutes` }} ·
            {{ turns[hovered].attempts_per_second?.toFixed(1) ?? '—' }} attempts per second
          </p>
          <p v-if="turns[hovered].new_records">{{ countLabel(turns[hovered].new_records) }} new records</p>
        </div>
      </div>
    </div>
  </ChartFrame>
</template>
