<script lang="ts" setup>
import RunTiles from '@/components/RunTiles.vue'
import { runDescription } from '@shared/gameStory'
import { searchLine, stuckLine } from '@/speedrun/speedrun'
import type { Speedrun } from '@shared/types'
import { localTime } from '@shared/time'

defineProps<{ speedrun: Speedrun }>()
</script>

<template>
  <div>
    <p v-if="runDescription(speedrun)" class="mb-5 leading-relaxed text-text-secondary">
      {{ runDescription(speedrun) }}
    </p>
    <RunTiles :speedrun="speedrun" />
    <p class="mt-4 text-sm text-text-secondary">
      <strong class="text-text-primary">Working on</strong> · {{ searchLine(speedrun) }}
    </p>
    <p v-if="speedrun.stuck" class="mt-2 text-sm font-bold text-[#ff7184]">
      {{ stuckLine(speedrun.stuck, localTime(new Date(speedrun.stuck.since))) }}
    </p>
  </div>
</template>
