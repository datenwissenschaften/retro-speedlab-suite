<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { percentLabel } from '@shared/naming'
import { AI_COLOR } from '@/mining/mining'
import { type KindRate, kindName } from '@/search/search'

const props = defineProps<{ kinds: KindRate[] }>()

const WIDTH = 720
const LABEL = 120
const VALUE = 210
const BAR = 14
const ROW = BAR + 18
const RADIUS = 4
const PER_HOUR = 3600
const STAGGER_MS = 80

const most = computed(() => Math.max(...props.kinds.map((item) => item.rate), Number.EPSILON))
const length = (rate: number) => Math.max(1, (rate / most.value) * (WIDTH - LABEL - VALUE))
const height = computed(() => props.kinds.length * ROW)
const path = (y: number, rate: number) => {
  const width = length(rate)
  const radius = Math.min(RADIUS, width)
  return `M ${LABEL} ${y} H ${LABEL + width - radius} Q ${LABEL + width} ${y} ${LABEL + width} ${y + radius} V ${y + BAR - radius} Q ${LABEL + width} ${y + BAR} ${LABEL + width - radius} ${y + BAR} H ${LABEL} Z`
}
const perHour = (rate: number) => (rate * PER_HOUR).toFixed(1)
const bars = computed(() => props.kinds.map((item, index) => ({ item, top: index * ROW + 8 })))

const hovered = ref<{ item: KindRate; y: number } | null>(null)
const tableRows = computed(() =>
  props.kinds.map((item) => [kindName(item.kind), perHour(item.rate), percentLabel(item.share), item.turns]),
)
</script>

<template>
  <ChartFrame
    :columns="['Worker kind', 'Frames saved per worker-hour', 'Share of worker time', 'Turns']"
    :rows="tableRows"
    text="How many frames one worker of each kind saves in an hour of its own time, over the turns above. The bandit gives more workers to the kinds that save the most."
    title="Which workers save the most"
  >
    <div class="relative" @mouseleave="hovered = null">
      <svg
        :viewBox="`0 0 ${WIDTH} ${height}`"
        aria-label="Frames saved per worker-hour by worker kind"
        class="w-full"
        role="img"
      >
        <g
          v-for="(bar, index) in bars"
          :key="bar.item.kind"
          class="cursor-pointer outline-none"
          tabindex="0"
          @blur="hovered = null"
          @focus="hovered = { item: bar.item, y: bar.top }"
          @mouseenter="hovered = { item: bar.item, y: bar.top }"
        >
          <rect :height="ROW" :width="WIDTH" :y="bar.top - 8" fill="transparent" x="0" />
          <text :x="LABEL - 10" :y="bar.top + BAR - 2" class="chart-label" text-anchor="end">
            {{ kindName(bar.item.kind) }}
          </text>
          <path
            :d="path(bar.top, bar.item.rate)"
            :fill="AI_COLOR"
            :style="{ animationDelay: `${index * STAGGER_MS}ms` }"
            class="search-bar-across"
          />
          <text :x="LABEL + length(bar.item.rate) + 6" :y="bar.top + BAR - 2" class="chart-value">
            {{ perHour(bar.item.rate) }} frames per hour · {{ percentLabel(bar.item.share) }} of the time
          </text>
        </g>
      </svg>
      <div
        v-if="hovered"
        :style="{ left: `${((LABEL + 80) / WIDTH) * 100}%`, top: `${((hovered.y + ROW) / height) * 100}%` }"
        class="chart-tooltip"
      >
        <p class="font-bold text-text-primary">{{ kindName(hovered.item.kind) }}</p>
        <p>{{ perHour(hovered.item.rate) }} frames saved per worker-hour</p>
        <p>{{ percentLabel(hovered.item.share) }} of the workers' time over {{ hovered.item.turns }} turns</p>
      </div>
    </div>
  </ChartFrame>
</template>
