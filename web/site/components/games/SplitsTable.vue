<script lang="ts" setup>
import { stopwatch } from '@shared/runtime'
import { savedLine, splitRows } from '@/speedrun/speedrun'
import type { Speedrun } from '@shared/types'

defineProps<{ speedrun: Speedrun; searching: boolean }>()
</script>

<template>
  <div class="overflow-x-auto border border-primary/30">
    <table class="w-full text-left text-sm">
      <thead class="border-b border-primary/40 text-[10px] uppercase tracking-widest text-text-secondary">
        <tr>
          <th class="px-4 py-3">Level</th>
          <th class="px-4 py-3">Progress</th>
          <th class="px-4 py-3">Level time</th>
          <th class="px-4 py-3">Split</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-primary/20">
        <tr
          v-for="row in splitRows(speedrun, searching)"
          :key="row.level"
          :class="{
            'opacity-50': !row.current && row.time === null && row.practice === null && row.progress === null,
            'bg-secondary/10': row.current,
          }"
        >
          <td class="whitespace-nowrap px-4 py-3 font-bold text-text-primary">
            {{ row.level }}
            <span
              v-if="row.current"
              class="pixel-type mt-1 flex items-center gap-1.5 text-[8px] uppercase tracking-wider text-secondary"
            >
              <span aria-hidden="true" class="h-1.5 w-1.5 animate-pulse rounded-full bg-secondary" />
              Searching now
            </span>
          </td>
          <td :class="row.beaten ? 'font-bold text-[#6fe38a]' : 'text-text-secondary'" class="px-4 py-3">
            {{ row.beaten ? '✓ beaten' : (row.progress ?? '—') }}
          </td>
          <td
            :class="{ italic: row.time === null && row.practice !== null }"
            :title="row.time === null && row.practice !== null ? 'Practised as a single level' : ''"
            class="px-4 py-3 text-text-secondary"
          >
            {{ stopwatch(row.time ?? row.practice) }}
            <span v-if="row.saved !== null" class="block text-[11px] font-bold text-[#6fe38a]">
              {{ savedLine(row.saved) }}
            </span>
          </td>
          <td class="px-4 py-3 font-extrabold text-primary">{{ stopwatch(row.split) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
