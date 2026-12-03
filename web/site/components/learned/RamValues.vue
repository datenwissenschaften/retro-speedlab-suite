<script lang="ts" setup>
import { BadgeCheck } from 'lucide-vue-next'
import { addressLabel } from '@/learned/knowledge'
import type { RamValue } from '@shared/types'

defineProps<{ values: RamValue[] }>()
</script>

<template>
  <section aria-labelledby="ram-title" class="space-y-4">
    <div class="space-y-1">
      <h2 id="ram-title" class="section-title">What the memory means</h2>
      <p class="text-sm text-text-secondary">
        Addresses in the game's memory tied to something in the game. Verified ones were checked in the game.
      </p>
    </div>
    <ul class="panel divide-y divide-primary/20">
      <li
        v-for="value in values"
        :key="value.address"
        class="grid grid-cols-[5.5rem_minmax(0,1fr)] items-start gap-x-4 gap-y-1 px-5 py-3 sm:grid-cols-[6rem_minmax(0,1fr)_auto]"
      >
        <code class="pixel-type pt-0.5 text-sm text-primary">{{ addressLabel(value.address) }}</code>
        <div class="min-w-0">
          <p class="break-words font-bold text-text-primary">{{ value.name }}</p>
          <p class="break-words text-sm text-text-secondary">{{ value.meaning }}</p>
        </div>
        <span
          :class="
            value.verified ? 'border-[#6fe38a]/60 text-[#6fe38a]' : 'border-text-secondary/40 text-text-secondary'
          "
          class="col-start-2 inline-flex w-fit items-center gap-1.5 border px-2 py-1 text-[11px] uppercase tracking-wider sm:col-start-3"
        >
          <BadgeCheck v-if="value.verified" aria-hidden="true" class="h-3.5 w-3.5" />
          {{ value.verified ? 'Verified' : 'Not verified yet' }}
        </span>
      </li>
    </ul>
  </section>
</template>
