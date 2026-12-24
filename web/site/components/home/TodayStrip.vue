<script lang="ts" setup>
import { Gamepad2 } from 'lucide-vue-next'
import type { TodayItem } from '@/home/today'

defineProps<{ items: TodayItem[] }>()
const emit = defineEmits<{ play: [item: TodayItem] }>()
</script>

<template>
  <ul class="grid gap-4 sm:grid-cols-2">
    <li v-for="item in items" :key="item.key" class="cartridge flex flex-wrap items-center justify-between gap-4 p-5">
      <div>
        <p class="eyebrow text-primary">{{ item.label }}</p>
        <p class="display-type mt-1 text-xl tracking-wide text-text-primary">{{ item.title }}</p>
        <p class="pixel-type mt-1 text-xs text-secondary">{{ item.line }}</p>
      </div>
      <a
        :href="item.href"
        class="action-primary pixel-type min-h-11 gap-2 text-xs uppercase tracking-wider no-underline"
        rel="noopener noreferrer"
        :aria-label="`Press START: ${item.title}`"
        target="_blank"
        @click="emit('play', item)"
      >
        <Gamepad2 aria-hidden="true" class="h-4 w-4" />
        Press START
      </a>
    </li>
  </ul>
</template>
