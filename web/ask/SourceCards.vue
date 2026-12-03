<script lang="ts" setup>
import SqlCard from './SqlCard.vue'
import type { PageShown, QueryShown } from './ask'

defineProps<{ pages: PageShown[]; queries: QueryShown[] }>()
</script>

<template>
  <div v-if="pages.length + queries.length > 0" class="cards" aria-label="Sources">
    <a v-for="page in pages" :key="page.url" :href="page.url" class="card doc" rel="noopener" target="_blank">
      <span class="glyph" aria-hidden="true">§</span>
      <span class="title">{{ page.title }}</span>
      <span class="where">docs</span>
    </a>
    <SqlCard v-for="query in queries" :key="query.sql" :query="query" />
  </div>
</template>

<style scoped src="./cards.css"></style>
