<script lang="ts" setup>
import { computed, ref } from 'vue'
import { portrait } from '@shared/art'
import type { Timeline, TimelineBlock } from '@/lab/types'

const props = defineProps<{ timeline: Timeline }>()

const WIDTH = 780
const LABEL = 140
const LANE = 46
const AVATAR = 40
const AXIS = 24
const PLAY_SECONDS = 6
const SECONDS_PER_MINUTE = 60

const length = computed(() =>
  Math.max(1, ...props.timeline.blocks.map((block) => block.end), ...props.timeline.handoffs.map((h) => h.at)),
)
const height = computed(() => props.timeline.lanes.length * LANE + AXIS)
const x = (seconds: number) => LABEL + (seconds / length.value) * (WIDTH - LABEL - 8)
const laneY = (lane: number) => lane * LANE + LANE / 2
const delay = (seconds: number) => `${(seconds / length.value) * PLAY_SECONDS}s`

const ticks = computed(() => {
  const minutes = length.value / SECONDS_PER_MINUTE
  const step = minutes > 40 ? 10 : minutes > 12 ? 5 : minutes > 4 ? 2 : 1
  return Array.from({ length: Math.floor(minutes / step) + 1 }, (_, index) => index * step)
})

const arrow = (at: number, source: number, target: number) => {
  const start = laneY(source)
  const end = laneY(target) - (target > source ? 8 : -8)
  const bend = x(at) + 14
  return `M ${x(at)} ${start} C ${bend} ${start}, ${bend} ${end}, ${x(at)} ${end}`
}

const clock = (seconds: number) =>
  `${Math.floor(seconds / SECONDS_PER_MINUTE)}:${String(Math.round(seconds % SECONDS_PER_MINUTE)).padStart(2, '0')}`

const hovered = ref<TimelineBlock | null>(null)
const play = ref(0)
</script>

<template>
  <figure class="space-y-2">
    <div class="relative overflow-x-auto">
      <svg
        :key="play"
        :viewBox="`0 0 ${WIDTH} ${height}`"
        class="timeline min-w-[560px] w-full"
        role="img"
        aria-label="Timeline of the lab run: the lead and every subagent, their tool calls and hand-offs"
        @mouseleave="hovered = null"
      >
        <g v-for="(lane, index) in timeline.lanes" :key="lane">
          <rect :height="LANE - 4" :width="WIDTH - LABEL" :x="LABEL" :y="index * LANE + 2" class="timeline-lane" />
          <image
            v-if="portrait(lane)"
            :height="AVATAR"
            :href="portrait(lane) ?? undefined"
            :width="AVATAR"
            :x="2"
            :y="laneY(index) - AVATAR / 2"
          />
          <text :x="AVATAR + 12" :y="laneY(index) + 4" class="chart-label timeline-role">{{ lane }}</text>
        </g>
        <g class="chart-grid">
          <g v-for="minute in ticks" :key="minute">
            <line :x1="x(minute * 60)" :x2="x(minute * 60)" :y1="0" :y2="height - AXIS" />
            <text :x="x(minute * 60)" :y="height - 6" text-anchor="middle">{{ minute }} min</text>
          </g>
        </g>
        <rect
          v-for="(block, index) in timeline.blocks"
          :key="index"
          :class="block.failed ? 'outcome-rejected' : 'outcome-deployed'"
          :height="LANE - 12"
          :style="{ animationDelay: delay(block.start) }"
          :width="Math.max(3, x(block.end) - x(block.start))"
          :x="x(block.start)"
          :y="block.lane * LANE + 6"
          class="timeline-block"
          rx="2"
          @mouseenter="hovered = block"
        />
        <path
          v-for="(handoff, index) in timeline.handoffs"
          :key="`h${index}`"
          :d="arrow(handoff.at, handoff.source, handoff.target)"
          :style="{ animationDelay: delay(handoff.at) }"
          class="timeline-handoff"
          marker-end="url(#handoff-head)"
        />
        <defs>
          <marker id="handoff-head" markerHeight="6" markerWidth="6" orient="auto" refX="5" refY="3">
            <path class="timeline-handoff-head" d="M0,0 L6,3 L0,6 z" />
          </marker>
        </defs>
        <line
          :style="{ animationDuration: `${PLAY_SECONDS}s`, '--travel': `${WIDTH - LABEL - 8}px` }"
          :x1="LABEL"
          :x2="LABEL"
          :y1="0"
          :y2="height - AXIS"
          class="timeline-playhead"
        />
      </svg>
      <p v-if="hovered" class="chart-tooltip timeline-tooltip">
        <span class="font-bold text-text-primary">{{ hovered.name }}</span>
        · {{ timeline.lanes[hovered.lane] }} · at {{ clock(hovered.start) }} for
        {{ clock(hovered.end - hovered.start) }}
        <span v-if="hovered.failed" class="text-text-primary"> · failed</span>
      </p>
    </div>
    <figcaption class="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-text-secondary">
      <span class="flex items-center gap-2"><span class="outcome-swatch outcome-deployed" />Tool call</span>
      <span class="flex items-center gap-2"><span class="outcome-swatch outcome-rejected" />Failed tool call</span>
      <span class="flex items-center gap-2"><span class="handoff-swatch" />Hand-off to a subagent</span>
      <button class="ml-auto min-h-11 underline decoration-dotted" type="button" @click="play += 1">Replay</button>
    </figcaption>
  </figure>
</template>
