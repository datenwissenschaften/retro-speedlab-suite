<script lang="ts" setup>
import { Download } from 'lucide-vue-next'
import { filmstripUrl, movieUrl } from '@/games/games'
import type { LabGame } from '@/games/types'

defineProps<{ game: LabGame }>()
</script>

<template>
  <section class="space-y-3">
    <h3 class="display-type text-xl tracking-wide text-text-primary">The record movie</h3>
    <p class="text-sm text-text-secondary">
      Twelve frames spread over the verified run. Under each frame: its frame index and the buttons held.
    </p>
    <img
      :alt="`Contact sheet of twelve frames of the ${game.title} record run, each labelled with its frame index and the buttons held`"
      :src="filmstripUrl(game.slug)"
      class="w-full border border-primary/40"
      height="768"
      loading="lazy"
      width="1024"
    />
    <a
      :href="movieUrl(game.slug)"
      class="inline-flex min-h-11 items-center gap-2 border border-primary/40 px-3 py-2 text-sm font-bold text-text-secondary no-underline transition-colors hover:border-secondary hover:text-secondary"
    >
      <Download aria-hidden="true" class="h-4 w-4" />
      Download the movie (one line per input: the buttons held and the frames at 60 per second)
    </a>
  </section>
</template>
