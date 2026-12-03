<script lang="ts" setup>
import type { LevelGoal } from '@shared/types'

defineProps<{ levels: LevelGoal[] }>()
</script>

<template>
  <section aria-labelledby="goals-title" class="space-y-4">
    <div class="space-y-1">
      <h2 id="goals-title" class="section-title">Goals per level</h2>
      <p class="text-sm text-text-secondary">What each level asks for and the way through it.</p>
    </div>
    <ol class="grid gap-4 lg:grid-cols-2">
      <li v-for="level in levels" :key="level.name" class="panel min-w-0 p-5 md:p-6">
        <p class="eyebrow">{{ level.name }}</p>
        <h3 class="display-type mt-2 break-words text-xl tracking-wide text-text-primary">
          {{ level.goal }}
        </h3>
        <p class="mt-2 text-sm leading-relaxed text-text-secondary">{{ level.route }}</p>
        <ul v-if="level.hazards.length" class="mt-3 flex flex-wrap gap-2">
          <li
            v-for="hazard in level.hazards"
            :key="hazard"
            class="border border-[#ff6b7f]/50 px-2 py-1 text-[11px] uppercase tracking-wider text-[#ff9aa8]"
          >
            {{ hazard }}
          </li>
        </ul>
      </li>
    </ol>
  </section>
</template>
