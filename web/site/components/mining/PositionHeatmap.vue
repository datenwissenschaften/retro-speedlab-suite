<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { countLabel } from '@shared/naming'
import { frameSeconds, logShare, positionGrid, rampColor } from '@/mining/mining'
import type { PositionCell } from '@/mining/types'

const props = defineProps<{ cells: PositionCell[]; levels: string[] }>()

const CELL = 6
const PAD = 2
const TOP_CELLS = 30
const SCALE_STEPS = 24

const level = ref(props.levels[0])
const grid = computed(() => positionGrid(props.cells, level.value))
const width = computed(() => (grid.value === null ? 0 : grid.value.columns * CELL + PAD * 2))
const height = computed(() => (grid.value === null ? 0 : grid.value.rows * CELL + PAD * 2))
const range = (cell: number, pixels: number) => `${cell * pixels}–${(cell + 1) * pixels - 1}`

const hovered = ref<PositionCell | null>(null)
const tableRows = computed(() => {
  const known = grid.value
  if (known === null) return []
  return [...known.cells]
    .sort((one, other) => other.frames - one.frames)
    .slice(0, TOP_CELLS)
    .map((cell) => [range(cell.cell_x, known.pixels), range(cell.cell_y, known.pixels), countLabel(cell.frames)])
})
const scale = Array.from({ length: SCALE_STEPS }, (_, step) => rampColor(step / (SCALE_STEPS - 1)))
</script>

<template>
  <ChartFrame
    :columns="['x (px)', 'y (px)', 'Frames']"
    :rows="tableRows"
    text="Where the player stood on each frame of the record, in 16-pixel cells; y grows down the screen as in the game. The table lists the 30 cells the run spent the most frames in."
    title="Where the run goes"
  >
    <template #controls>
      <div class="flex flex-wrap gap-2" role="group" aria-label="Level">
        <button
          v-for="name in levels"
          :key="name"
          :aria-pressed="name === level"
          :class="name === level ? 'border-primary text-text-primary' : 'border-primary/30 text-text-secondary'"
          class="min-h-11 border px-3 text-sm"
          type="button"
          @click="level = name"
        >
          {{ name }}
        </button>
      </div>
    </template>
    <div v-if="grid" class="space-y-2">
      <div class="relative overflow-x-auto" @mouseleave="hovered = null">
        <svg
          :aria-label="`Frames per position in ${level}`"
          :style="{ minWidth: `${Math.min(width * 2, 1400)}px` }"
          :viewBox="`0 0 ${width} ${height}`"
          class="w-full"
          role="img"
        >
          <rect
            v-for="cell in grid.cells"
            :key="`${cell.cell_x}-${cell.cell_y}`"
            :fill="rampColor(logShare(cell.frames, grid.most))"
            :height="CELL - 1"
            :width="CELL - 1"
            :x="PAD + (cell.cell_x - grid.left) * CELL"
            :y="PAD + (cell.cell_y - grid.top) * CELL"
            @mouseenter="hovered = cell"
          />
        </svg>
      </div>
      <div class="flex flex-wrap items-center gap-3 text-xs text-text-secondary">
        <span>1 frame</span>
        <span class="flex h-2 w-40" aria-hidden="true">
          <span v-for="color in scale" :key="color" :style="{ background: color }" class="flex-1" />
        </span>
        <span>{{ countLabel(grid.most) }} frames in one cell (log scale)</span>
        <span v-if="hovered" class="font-bold text-text-primary" aria-live="polite">
          x {{ range(hovered.cell_x, grid.pixels) }}, y {{ range(hovered.cell_y, grid.pixels) }}:
          {{ countLabel(hovered.frames) }} frames · {{ frameSeconds(hovered.frames).toFixed(2) }} s
        </span>
      </div>
    </div>
  </ChartFrame>
</template>
