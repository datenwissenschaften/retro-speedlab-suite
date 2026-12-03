<script lang="ts" setup>
import { API_BASE_URL } from '@shared/api'
import { stopwatch } from '@shared/runtime'

defineProps<{ game: string; version: string; seconds: number }>()
</script>

<template>
  <section aria-label="The full run" class="panel p-4 md:p-5">
    <h2 class="section-title">The full run</h2>
    <video
      :key="version"
      :src="`${API_BASE_URL}/games/${game}/run.mp4?v=${version}`"
      class="mt-4 aspect-video w-full border border-primary/40 bg-black"
      autoplay
      controls
      loop
      muted
      playsinline
    />
    <p class="pixel-type mt-3 text-[9px] uppercase tracking-wider text-text-secondary">
      Beaten from power-on in {{ stopwatch(seconds) }}
    </p>
  </section>
</template>
