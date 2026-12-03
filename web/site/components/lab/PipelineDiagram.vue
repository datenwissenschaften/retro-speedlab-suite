<script lang="ts" setup>
import { Rocket, Search, ShieldCheck } from 'lucide-vue-next'
import { PIPELINE } from '@/lab/pipeline'

const CYCLE_SECONDS = 5
const ICONS = { search: Search, verifier: ShieldCheck, ship: Rocket }
const delay = (index: number) => `${(index * CYCLE_SECONDS) / PIPELINE.length}s`
</script>

<template>
  <ol aria-label="How a faster run is made" class="flex flex-col items-stretch gap-2 lg:flex-row lg:items-center">
    <template v-for="(step, index) in PIPELINE" :key="step.id">
      <li :style="{ animationDelay: delay(index) }" class="pipeline-step panel flex-1">
        <div class="p-4">
          <span class="flex items-center gap-2">
            <component :is="ICONS[step.id]" aria-hidden="true" class="h-5 w-5 text-secondary" />
            <span class="eyebrow text-primary">Step {{ index + 1 }}</span>
          </span>
          <span class="display-type mt-2 block text-base tracking-wide text-text-primary">{{ step.title }}</span>
          <span class="mt-1 block text-xs leading-relaxed text-text-secondary">{{ step.summary }}</span>
        </div>
      </li>
      <li v-if="index < PIPELINE.length - 1" aria-hidden="true" class="flex justify-center">
        <svg class="h-6 w-6 rotate-90 lg:rotate-0" viewBox="0 0 24 24">
          <path class="pipeline-flow" d="M2 12 H20" fill="none" stroke="var(--mint)" stroke-width="2" />
          <path d="M16 7 L22 12 L16 17" fill="none" stroke="var(--mint)" stroke-width="2" />
        </svg>
      </li>
    </template>
  </ol>
</template>
