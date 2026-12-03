<script lang="ts" setup>
import { spriteImage } from '@/learned/knowledge'
import type { Sprite } from '@shared/types'

defineProps<{ sprites: Sprite[] }>()
</script>

<template>
  <section aria-labelledby="sprites-title" class="space-y-4">
    <div class="space-y-1">
      <h2 id="sprites-title" class="section-title">Sprites</h2>
      <p class="text-sm text-text-secondary">Every sprite on the game's cartridge, by the name the game gives it.</p>
    </div>
    <ol class="grid grid-cols-[repeat(auto-fill,minmax(8rem,1fr))] gap-3">
      <li v-for="sprite in sprites" :key="sprite.signature" class="panel flex flex-col items-center gap-3 p-4">
        <img
          :alt="sprite.name"
          :src="spriteImage(sprite)"
          class="h-16 w-16 object-contain [image-rendering:pixelated]"
        />
        <p class="display-type break-words text-center text-sm text-text-primary">{{ sprite.name }}</p>
      </li>
    </ol>
  </section>
</template>
