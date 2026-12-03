<script lang="ts" setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { useRequest } from '@/composables/useRequest'
import { devlogPosts } from '@/lab/devlog'
import { speedlabApi } from '@/services/speedlab'
import { reportTitle } from '@shared/time'

const { data, loading, error } = useRequest(null, speedlabApi.getDevlogSources)
const posts = computed(() => (data.value === null ? [] : devlogPosts(data.value)))
</script>

<template>
  <section id="devlog" aria-labelledby="devlog-title" class="space-y-4">
    <p class="eyebrow">The lab's notes</p>
    <h2 id="devlog-title" class="display-type text-2xl tracking-wide text-text-primary md:text-3xl">Devlog</h2>
    <p class="max-w-3xl text-base leading-relaxed text-text-secondary">
      Every lab run writes a report of what it changed and found. These are the reports as they were written, newest
      first, with the run's own numbers.
    </p>
    <p v-if="loading" class="text-sm text-text-secondary">Loading the reports...</p>
    <p v-else-if="error" class="text-sm text-text-secondary">{{ error }}</p>
    <p v-else-if="!posts.length" class="text-sm text-text-secondary">No lab report yet.</p>
    <ol v-else class="space-y-4">
      <li v-for="post in posts" :key="`${post.slug}-${post.stamp}`">
        <article class="panel space-y-3 p-5 md:p-6">
          <p class="eyebrow text-primary">
            <RouterLink :to="{ path: '/progress', query: { game: post.slug }, hash: '#run' }">{{
              post.title
            }}</RouterLink>
            · {{ reportTitle(post.stamp) }}
          </p>
          <h3 class="display-type text-xl tracking-wide text-text-primary">{{ post.headline }}</h3>
          <ul class="list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-text-secondary">
            <li v-for="line in post.lines" :key="line">{{ line }}</li>
          </ul>
          <p class="text-sm font-bold text-text-primary">{{ post.facts }}</p>
          <p class="text-sm text-text-secondary">{{ post.progress }}</p>
        </article>
      </li>
    </ol>
  </section>
</template>
