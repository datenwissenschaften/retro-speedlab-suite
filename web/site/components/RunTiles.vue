<script lang="ts" setup>
import { computed } from 'vue'
import { stopwatch } from '@shared/runtime'
import { levelsBeaten } from '@shared/speedrun'
import type { Speedrun } from '@shared/types'

const props = defineProps<{ speedrun: Speedrun }>()

const tiles = computed(() => [
  { label: 'Run time', value: stopwatch(props.speedrun.seconds) },
  { label: 'Levels cleared', value: levelsBeaten(props.speedrun) },
  { label: 'Frames', value: props.speedrun.frames.toLocaleString('en') },
])
</script>

<template>
  <div class="grid grid-cols-3 gap-3">
    <div v-for="tile in tiles" :key="tile.label" class="border border-primary/30 bg-bg-default/50 p-3">
      <p class="pixel-type text-[9px] uppercase tracking-wider text-secondary">{{ tile.label }}</p>
      <span class="display-type mt-1 block text-2xl text-text-primary">{{ tile.value }}</span>
    </div>
  </div>
</template>
