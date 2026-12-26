<script lang="ts" setup>
import type { PageShown } from './ask'

defineProps<{ pages: PageShown[] }>()
</script>

<template>
  <div v-if="pages.length > 0" class="cards" aria-label="Sources">
    <a v-for="page in pages" :key="page.url" :href="page.url" class="card doc" rel="noopener" target="_blank">
      <span class="glyph" aria-hidden="true">§</span>
      <span class="title">{{ page.title }}</span>
      <span class="where">docs</span>
    </a>
  </div>
</template>

<style scoped src="./cards.css"></style>
