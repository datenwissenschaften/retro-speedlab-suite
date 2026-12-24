<script lang="ts" setup>
import { computed, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import { postOf } from '@/blog/posts'
import { setHead } from '@/router/head'

const route = useRoute()
const post = computed(() => postOf(String(route.params.slug)))

watchEffect(() => {
  if (post.value === null) return
  setHead(post.value.title, post.value.description)
  ;(document.querySelector('link[rel="canonical"]') as HTMLLinkElement).href = post.value.canonical
})
</script>

<template>
  <article v-if="post !== null" class="panel space-y-6 p-6 md:p-8">
    <RouterLink class="eyebrow no-underline" to="/blog">Blog</RouterLink>
    <h1 class="display-type text-3xl tracking-wide text-text-primary md:text-4xl">{{ post.title }}</h1>
    <p class="text-xs uppercase tracking-[0.18em] text-text-secondary">{{ post.date }}</p>
    <img :alt="post.coverAlt" class="w-full border-2 border-primary/50" :src="post.cover" />
    <!-- eslint-disable-next-line vue/no-v-html -- the backend's critic approved this article before it was committed -->
    <div class="post-body text-text-secondary leading-relaxed" v-html="post.html"></div>
  </article>
</template>

<style scoped>
.post-body :deep(h2) {
  margin-top: 2rem;
  font-size: 1.5rem;
  color: var(--color-text-primary);
}

.post-body :deep(p),
.post-body :deep(ul),
.post-body :deep(ol),
.post-body :deep(pre),
.post-body :deep(img) {
  margin-top: 1rem;
}

.post-body :deep(ul) {
  list-style: disc;
  padding-left: 1.5rem;
}

.post-body :deep(ol) {
  list-style: decimal;
  padding-left: 1.5rem;
}

.post-body :deep(pre) {
  overflow-x: auto;
  padding: 1rem;
  background: rgba(0, 0, 0, 0.3);
}

.post-body :deep(a) {
  color: var(--color-primary);
}
</style>
