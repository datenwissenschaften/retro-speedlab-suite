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
  <dl class="hud">
    <div v-for="tile in tiles" :key="tile.label">
      <dt>{{ tile.label }}</dt>
      <dd>{{ tile.value }}</dd>
    </div>
  </dl>
</template>
