<script lang="ts" setup>
import { computed } from 'vue'
import { genreFamilies } from '@/games/games'
import type { LabGame, SwitcherLayout } from '@/games/types'

const props = defineProps<{ games: LabGame[] }>()
const family = defineModel<string | null>('family', { required: true })
const layout = defineModel<SwitcherLayout>('layout', { required: true })

const LAYOUTS: { value: SwitcherLayout; label: string }[] = [
  { value: 'cards', label: 'Covers' },
  { value: 'list', label: 'List' },
]

const filters = computed(() => [
  { family: null, label: 'All', count: props.games.length },
  ...genreFamilies(props.games).map((shown) => ({ ...shown, label: shown.family })),
])
const chip = (active: boolean) =>
  active
    ? 'border-primary bg-primary/15 text-text-primary'
    : 'border-primary/30 text-text-secondary hover:border-primary/70'
</script>

<template>
  <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
    <div aria-label="Filter by genre" class="flex flex-wrap gap-2" role="group">
      <button
        v-for="filter in filters"
        :key="filter.label"
        :aria-pressed="family === filter.family"
        :class="chip(family === filter.family)"
        class="min-h-9 border px-3 text-xs font-bold transition-colors"
        type="button"
        @click="family = filter.family"
      >
        {{ filter.label }} <span class="font-normal tabular-nums opacity-70">{{ filter.count }}</span>
      </button>
    </div>
    <div aria-label="Show games as" class="flex gap-2" role="group">
      <button
        v-for="option in LAYOUTS"
        :key="option.value"
        :aria-pressed="layout === option.value"
        :class="chip(layout === option.value)"
        class="min-h-9 border px-3 text-xs font-bold transition-colors"
        type="button"
        @click="layout = option.value"
      >
        {{ option.label }}
      </button>
    </div>
  </div>
</template>
