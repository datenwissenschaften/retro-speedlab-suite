<script lang="ts" setup>
import type { Creature } from '@/learned/knowledge'

defineProps<{ creature: Creature; label: string }>()
</script>

<template>
  <article class="panel card-lift min-w-0 p-5">
    <div class="flex items-center gap-4">
      <img
        v-if="creature.image"
        :alt="creature.name"
        :src="creature.image"
        class="h-12 w-12 shrink-0 object-contain [image-rendering:pixelated]"
      />
      <h3 class="display-type break-words text-xl tracking-wide text-text-primary">{{ creature.name }}</h3>
    </div>
    <p class="mt-2 text-sm leading-relaxed text-text-secondary">{{ creature.text }}</p>
    <p v-if="creature.detail" class="mt-3 text-xs text-secondary">
      <span class="eyebrow mr-2 text-[0.6rem] text-primary">{{ label }}</span>{{ creature.detail }}
    </p>
  </article>
</template>
