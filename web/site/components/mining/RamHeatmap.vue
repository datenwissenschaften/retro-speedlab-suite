<script lang="ts" setup>
import { computed, ref } from 'vue'
import ChartFrame from '@/components/mining/ChartFrame.vue'
import { countLabel, percentLabel } from '@shared/naming'
import { ramGrid, rampColor } from '@/mining/mining'
import type { RamCell } from '@/mining/types'

const props = defineProps<{ cells: RamCell[]; labels: string[]; levels: string[] }>()

const LABEL = 110
const ROW = 22
const AXIS = 22
const WIDTH = 720
const GAP = 2

const grids = computed(() =>
  props.labels.map((label) => ramGrid(props.cells, label, props.levels)).filter((grid) => grid.columns.length > 0),
)
const columnWidth = (count: number) => (WIDTH - LABEL) / count
const valueLabel = (value: number, width: number) => (width === 1 ? `${value}` : `${value}–${value + width - 1}`)

const hovered = ref<{ label: string; level: string; value: string; frames: number; share: number } | null>(null)
const tableRows = computed(() =>
  grids.value.flatMap((grid) =>
    grid.rows.flatMap((row) =>
      grid.columns
        .filter((column) => row.frames.has(column.value))
        .map((column) => {
          const frames = row.frames.get(column.value) as number
          return [
            grid.label,
            row.level,
            valueLabel(column.value, column.width),
            countLabel(frames),
            percentLabel(frames / row.total),
          ]
        }),
    ),
  ),
)
</script>

<template>
  <ChartFrame
    :columns="['RAM value', 'Level', 'Value', 'Frames', 'Share of the level']"
    :rows="tableRows"
    text="The values the game shows viewers, read from its RAM on every frame of the record. Each cell is the share of a level's frames at that value; values with more than 32 steps are grouped into ranges."
    title="What the RAM shows"
  >
    <div class="space-y-6" @mouseleave="hovered = null">
      <figure v-for="grid in grids" :key="grid.label" class="space-y-1">
        <figcaption class="text-xs uppercase tracking-widest text-text-secondary">{{ grid.label }}</figcaption>
        <svg
          :aria-label="`Share of each level's frames per ${grid.label} value`"
          :viewBox="`0 0 ${WIDTH} ${grid.rows.length * ROW + AXIS}`"
          class="w-full"
          role="img"
        >
          <g v-for="(row, index) in grid.rows" :key="row.level">
            <text :x="LABEL - 8" :y="index * ROW + ROW / 2 + 4" class="chart-label" text-anchor="end">
              {{ row.level }}
            </text>
            <template v-for="(column, place) in grid.columns" :key="column.value">
              <rect
                v-if="row.frames.has(column.value)"
                :fill="rampColor((row.frames.get(column.value) as number) / row.total)"
                :height="ROW - GAP"
                :width="Math.max(1, columnWidth(grid.columns.length) - GAP)"
                :x="LABEL + place * columnWidth(grid.columns.length)"
                :y="index * ROW"
                @mouseenter="
                  hovered = {
                    label: grid.label,
                    level: row.level,
                    value: valueLabel(column.value, column.width),
                    frames: row.frames.get(column.value) as number,
                    share: (row.frames.get(column.value) as number) / row.total,
                  }
                "
              />
            </template>
          </g>
          <g class="chart-grid">
            <text :x="LABEL" :y="grid.rows.length * ROW + 14">{{ grid.columns[0].value }}</text>
            <text :x="WIDTH" :y="grid.rows.length * ROW + 14" text-anchor="end">
              {{ grid.columns[grid.columns.length - 1].value + grid.columns[grid.columns.length - 1].width - 1 }}
            </text>
          </g>
        </svg>
        <p
          v-if="hovered && hovered.label === grid.label"
          class="text-xs font-bold text-text-primary"
          aria-live="polite"
        >
          {{ hovered.level }}, {{ grid.label }} {{ hovered.value }}: {{ countLabel(hovered.frames) }} frames ·
          {{ percentLabel(hovered.share) }} of the level
        </p>
      </figure>
    </div>
  </ChartFrame>
</template>
