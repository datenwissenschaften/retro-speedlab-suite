<script lang="ts" setup>
import { API_BASE_URL } from '@shared/api'
import { stopwatch } from '@shared/runtime'
import type { Movie } from '@shared/types'

defineProps<{ game: string; movie: Movie; version: string }>()
</script>

<template>
  <section class="space-y-4">
    <h2 class="section-title">Best attempt · {{ movie.part }}</h2>
    <div class="panel p-4 md:p-5">
      <video
        :key="version"
        :src="`${API_BASE_URL}/games/${game}/movie.mp4?v=${version}`"
        class="aspect-video w-full border border-primary/40 bg-black"
        autoplay
        controls
        loop
        muted
        playsinline
      />
      <p class="pixel-type mt-3 text-[9px] uppercase tracking-wider text-text-secondary">
        {{ stopwatch(movie.seconds) }}
      </p>
    </div>
  </section>
</template>
