<script lang="ts" setup>
import FoldOut from '@/components/FoldOut.vue'
import type { Chapter } from '@/games/types'
import { track } from '@/tracking/analytics'

const props = defineProps<{ chapter: Chapter; game: string; number: number; title: string; opened: boolean }>()
</script>

<template>
  <FoldOut
    :id="`chapter-${chapter}`"
    :number="number"
    :opened="opened"
    :title="title"
    @open="track('chapter-open', { chapter: props.chapter, game: props.game })"
  >
    <template #summary><slot name="summary" /></template>
    <template #key><slot name="key" /></template>
    <slot />
  </FoldOut>
</template>
