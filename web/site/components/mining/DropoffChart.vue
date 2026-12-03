<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { countLabel, percentLabel } from '@shared/naming'
import { dropoffName } from '@/mining/dropoff'
import { HUMAN_COLOR } from '@/mining/mining'
import type { DropoffLevel } from '@/mining/types'

const props = defineProps<{ levels: DropoffLevel[] }>()

const WIDTH = 720
const LABEL = 120
const VALUE = 130
const BAR = 14
const ROW = BAR + 18
const RADIUS = 4

const length = (share: number) => Math.max(1, share * (WIDTH - LABEL - VALUE))
const height = computed(() => props.levels.length * ROW)
const path = (y: number, share: number) => {
  const width = length(share)
  const radius = Math.min(RADIUS, width)
  return `M ${LABEL} ${y} H ${LABEL + width - radius} Q ${LABEL + width} ${y} ${LABEL + width} ${y + radius} V ${y + BAR - radius} Q ${LABEL + width} ${y + BAR} ${LABEL + width - radius} ${y + BAR} H ${LABEL} Z`
}
const bars = computed(() => props.levels.map((level, index) => ({ level, top: index * ROW + 8 })))

const hovered = ref<{ level: DropoffLevel; y: number } | null>(null)
const tableRows = computed(() =>
  props.levels.map((level) => [
    dropoffName(level),
    countLabel(level.reached),
    countLabel(level.ended),
    percentLabel(level.ended_share),
  ]),
)
</script>

<template>
  <ChartFrame
    :columns="['Level', 'Runs that reached it', 'Ended there', 'Share']"
    :rows="tableRows"
    text="Of the campaign runs that reached a level, the share that ended there without a win: game over, or the tab closed mid-run."
    title="Share of runs that end on each level"
  >
    <div class="relative" @mouseleave="hovered = null">
      <svg
        :viewBox="`0 0 ${WIDTH} ${height}`"
        aria-label="Share of human campaign runs that end on each level"
        class="w-full"
        role="img"
      >
        <g
          v-for="bar in bars"
          :key="bar.level.level_index"
          class="cursor-pointer outline-none"
          tabindex="0"
          @blur="hovered = null"
          @focus="hovered = { level: bar.level, y: bar.top }"
          @mouseenter="hovered = { level: bar.level, y: bar.top }"
        >
          <rect :height="ROW" :width="WIDTH" :y="bar.top - 8" fill="transparent" x="0" />
          <text :x="LABEL - 10" :y="bar.top + BAR - 2" class="chart-label" text-anchor="end">
            {{ dropoffName(bar.level) }}
          </text>
          <path v-if="bar.level.ended > 0" :d="path(bar.top, bar.level.ended_share)" :fill="HUMAN_COLOR" />
          <text :x="LABEL + length(bar.level.ended_share) + 6" :y="bar.top + BAR - 2" class="chart-value">
            {{ percentLabel(bar.level.ended_share) }} · {{ countLabel(bar.level.ended) }} of
            {{ countLabel(bar.level.reached) }}
          </text>
        </g>
      </svg>
      <div
        v-if="hovered"
        :style="{ left: `${((LABEL + 80) / WIDTH) * 100}%`, top: `${((hovered.y + ROW) / height) * 100}%` }"
        class="chart-tooltip"
      >
        <p class="font-bold text-text-primary">{{ dropoffName(hovered.level) }}</p>
        <p>{{ countLabel(hovered.level.reached) }} runs reached it</p>
        <p>{{ countLabel(hovered.level.ended) }} ended there ({{ percentLabel(hovered.level.ended_share) }})</p>
      </div>
    </div>
  </ChartFrame>
</template>
