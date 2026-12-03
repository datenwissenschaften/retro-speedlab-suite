<script lang="ts" setup>
defineProps<{ label: string; headline: string; lines: string[] }>()
</script>

<template>
  <article class="panel h-full p-6">
    <p class="eyebrow text-primary">{{ label }}</p>
    <h3 class="display-type mt-3 text-lg tracking-wide text-text-primary">{{ headline }}</h3>
    <ul class="mt-3 space-y-2 text-sm leading-relaxed text-text-secondary">
      <li v-for="line in lines" :key="line" class="flex items-start gap-2">
        <span aria-hidden="true" class="text-primary">◆</span>
        <span class="hyphens-auto text-justify">{{ line }}</span>
      </li>
    </ul>
  </article>
</template>
