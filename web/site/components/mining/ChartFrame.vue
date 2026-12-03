<script lang="ts" setup>
import { ref } from 'vue'

defineProps<{ title: string; text: string; columns: string[]; rows: (string | number)[][] }>()

const table = ref(false)
</script>

<template>
  <section class="space-y-3">
    <div class="flex flex-wrap items-baseline justify-between gap-3">
      <h3 class="display-type text-xl tracking-wide text-text-primary">{{ title }}</h3>
      <button
        :aria-pressed="table"
        class="min-h-11 text-sm font-bold text-secondary hover:underline"
        type="button"
        @click="table = !table"
      >
        {{ table ? 'Show the chart' : 'Show as a table' }}
      </button>
    </div>
    <p class="text-sm text-text-secondary">{{ text }}</p>
    <slot name="controls" />
    <div v-if="table" class="max-h-96 overflow-auto border border-primary/30">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-primary/40 text-[10px] uppercase tracking-widest text-text-secondary">
          <tr>
            <th v-for="column in columns" :key="column" class="px-4 py-3">{{ column }}</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-primary/20 tabular-nums">
          <tr v-for="(row, index) in rows" :key="index">
            <td v-for="(cell, column) in row" :key="column" class="whitespace-nowrap px-4 py-2 text-text-secondary">
              {{ cell }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <slot v-else />
  </section>
</template>
