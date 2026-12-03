<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { countLabel } from '@shared/naming'
import { AI_COLOR } from '@/mining/mining'
import { type RewardPoint, valueTicks } from '@/search/search'

const props = defineProps<{ points: RewardPoint[] }>()

const WIDTH = 720
const HEIGHT = 240
const PAD = { top: 14, right: 110, bottom: 30, left: 56 }
const GRID_LINES = 5
const RAW_OPACITY = 0.35

const plotWidth = WIDTH - PAD.left - PAD.right
const plotHeight = HEIGHT - PAD.top - PAD.bottom
const firstRound = computed(() => props.points[0].round)
const lastRound = computed(() => Math.max(firstRound.value + 1, props.points[props.points.length - 1].round))
const ticks = computed(() =>
  valueTicks(
    Math.min(0, ...props.points.map((point) => point.reward)),
    Math.max(1, ...props.points.map((point) => point.reward)),
    GRID_LINES,
  ),
)
const low = computed(() => ticks.value[0])
const high = computed(() => ticks.value[ticks.value.length - 1])
const x = (round: number) => PAD.left + ((round - firstRound.value) / (lastRound.value - firstRound.value)) * plotWidth
const y = (reward: number) => PAD.top + plotHeight - ((reward - low.value) / (high.value - low.value)) * plotHeight
const line = (value: (point: RewardPoint) => number) =>
  props.points.map((point, index) => `${index ? 'L' : 'M'} ${x(point.round)} ${y(value(point))}`).join(' ')
const grid = computed(() => ticks.value.map((reward) => ({ reward, y: y(reward) })))
const last = computed(() => props.points[props.points.length - 1])

const hovered = ref<RewardPoint | null>(null)
const pointer = (event: MouseEvent) => {
  const box = (event.currentTarget as SVGElement).getBoundingClientRect()
  const round =
    firstRound.value +
    ((((event.clientX - box.left) / box.width) * WIDTH - PAD.left) / plotWidth) * (lastRound.value - firstRound.value)
  hovered.value = props.points.reduce((best, point) =>
    Math.abs(point.round - round) < Math.abs(best.round - round) ? point : best,
  )
}
const tableRows = computed(() =>
  props.points.map((point) => [point.round, countLabel(Math.round(point.reward)), countLabel(Math.round(point.trend))]),
)
</script>

<template>
  <ChartFrame
    :columns="['Round', 'Reward per episode', 'Mean of the last 10 rounds']"
    :rows="tableRows"
    text="The policy's newest training session on the GPU. Each round plays the game in parallel emulators, and the reward grows as the policy reaches new states faster."
    title="What the policy learns, round by round"
  >
    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-text-secondary">
      <span class="flex items-center gap-2">
        <span :style="{ borderColor: AI_COLOR }" aria-hidden="true" class="inline-block w-5 border-t-2" />
        Mean of the last 10 rounds
      </span>
      <span class="flex items-center gap-2">
        <span
          :style="{ borderColor: AI_COLOR, opacity: RAW_OPACITY }"
          aria-hidden="true"
          class="inline-block w-5 border-t"
        />
        Reward per episode
      </span>
    </div>
    <div class="overflow-x-auto">
      <div class="relative min-w-[560px]" @mouseleave="hovered = null">
        <svg
          :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
          aria-label="Reward per episode of each PPO round, with its 10-round mean"
          class="w-full"
          role="img"
          @mousemove="pointer"
        >
          <g class="chart-grid">
            <line
              v-for="item in grid"
              :key="item.reward"
              :x1="PAD.left"
              :x2="WIDTH - PAD.right"
              :y1="item.y"
              :y2="item.y"
            />
            <text v-for="item in grid" :key="`t${item.reward}`" :x="PAD.left - 8" :y="item.y + 4" text-anchor="end">
              {{ countLabel(Math.round(item.reward)) }}
            </text>
            <text :x="PAD.left" :y="HEIGHT - 8">Round {{ firstRound }}</text>
            <text :x="WIDTH - PAD.right" :y="HEIGHT - 8" text-anchor="end">Round {{ lastRound }}</text>
          </g>
          <path
            :d="line((point) => point.reward)"
            :opacity="RAW_OPACITY"
            :stroke="AI_COLOR"
            fill="none"
            stroke-linejoin="round"
            stroke-width="1"
          />
          <path
            :d="line((point) => point.trend)"
            :style="{ stroke: AI_COLOR }"
            class="run-line"
            pathLength="1"
            stroke-linejoin="round"
          />
          <text :x="x(last.round) + 8" :y="y(last.trend) + 4" class="chart-value">
            {{ countLabel(Math.round(last.trend)) }} now
          </text>
          <g v-if="hovered">
            <line
              :x1="x(hovered.round)"
              :x2="x(hovered.round)"
              :y1="PAD.top"
              :y2="PAD.top + plotHeight"
              class="run-crosshair"
            />
            <circle :cx="x(hovered.round)" :cy="y(hovered.trend)" :fill="AI_COLOR" class="chart-dot" r="4" />
          </g>
        </svg>
        <div v-if="hovered" :style="{ left: `${(x(hovered.round) / WIDTH) * 100}%` }" class="chart-tooltip">
          <p class="font-bold text-text-primary">Round {{ hovered.round }}</p>
          <p>{{ countLabel(Math.round(hovered.reward)) }} reward per episode</p>
          <p>{{ countLabel(Math.round(hovered.trend)) }} over the last 10 rounds</p>
        </div>
      </div>
    </div>
  </ChartFrame>
</template>
