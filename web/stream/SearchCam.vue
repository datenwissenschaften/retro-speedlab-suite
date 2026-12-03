<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  bestSeed,
  emblemOf,
  mosaicColumns,
  mosaicRows,
  roleName,
  roleOf,
  tileLine,
  tileName,
  workerNames,
  type Attempts,
} from './mosaic'
import type { SearchWorker } from '@shared/types'

const props = defineProps<{ attempts: Attempts; workers: SearchWorker[]; names: string[]; title: string }>()

const missing = ref(new Set<string>())
const best = computed(() => bestSeed(props.workers))
const named = computed(() => workerNames(props.workers, props.names))
const finder = computed(() => (best.value === null ? undefined : named.value.get(best.value)))
const tiles = computed(() =>
  props.attempts.seeds.map((seed) => {
    const worker = props.workers.find((candidate) => candidate.seed === seed)
    const role = roleOf(worker)
    return {
      seed,
      id: tileName(seed, worker, named.value),
      line: tileLine(worker),
      policy: worker?.mode === 'policy',
      role: role && !missing.value.has(role) ? role : null,
    }
  }),
)
const gridStyle = computed(() => ({
  gridTemplateColumns: `repeat(${mosaicColumns(tiles.value.length)}, minmax(0, 1fr))`,
  gridTemplateRows: `repeat(${mosaicRows(tiles.value.length)}, minmax(0, 1fr))`,
  aspectRatio: `${props.attempts.width} / ${props.attempts.height}`,
}))
const lost = (role: string) => {
  missing.value = new Set([...missing.value, role])
}
</script>

<template>
  <div class="search-cam">
    <div class="search-cam-mosaic" :style="gridStyle">
      <img class="search-cam-screens" :src="attempts.source" alt="What every search worker tries right now" />
      <figure
        v-for="tile in tiles"
        :key="tile.seed"
        class="search-cam-tile"
        :class="{ best: tile.seed === best, policy: tile.policy }"
      >
        <img
          v-if="tile.role"
          class="search-cam-emblem"
          :src="emblemOf(tile.role)"
          :alt="roleName(tile.role)"
          :title="roleName(tile.role)"
          @error="lost(tile.role)"
        />
        <figcaption>
          <b>{{ tile.id }}</b>
          <span>{{ tile.line }}</span>
        </figcaption>
      </figure>
    </div>
    <strong class="search-cam-title">{{ finder ? `Worker ${finder} found the way` : title }}</strong>
  </div>
</template>
