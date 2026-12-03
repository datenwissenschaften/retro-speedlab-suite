<script lang="ts" setup>
defineProps<{
  sections: { title: string; text: string; links?: { label: string; href: string }[] }[]
}>()
</script>

<template>
  <ul class="space-y-4">
    <li v-for="section in sections" :key="section.title" class="border border-primary/25 bg-bg-default/45 p-5">
      <h2 class="font-bold text-text-primary">{{ section.title }}</h2>
      <p class="mt-2 text-text-secondary leading-relaxed">{{ section.text }}</p>
      <p v-if="section.links" class="mt-2 flex flex-wrap gap-x-4 gap-y-1">
        <a
          v-for="link in section.links"
          :key="link.href"
          :href="link.href"
          class="text-primary hover:text-secondary no-underline"
          rel="noopener noreferrer"
          target="_blank"
        >
          {{ link.label }}
        </a>
      </p>
    </li>
  </ul>
</template>
