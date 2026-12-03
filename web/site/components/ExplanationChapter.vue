<script lang="ts" setup>
import type { Explanation } from '@/company/company'

defineProps<{ explanation: Explanation; eyebrow: string }>()
</script>

<template>
  <section class="explanation-chapter panel">
    <figure class="explanation-figure">
      <div aria-hidden="true" class="explanation-orbit" />
      <img :alt="explanation.alt" :src="explanation.image" class="explanation-art" decoding="async" loading="lazy" />
      <figcaption class="relative z-10 mt-1 text-center">
        <p class="eyebrow">{{ eyebrow }}</p>
        <h2 class="display-type mt-2 text-2xl text-text-primary md:text-3xl">{{ explanation.title }}</h2>
      </figcaption>
    </figure>
    <ol class="explanation-steps">
      <li v-for="paragraph in explanation.paragraphs" :key="paragraph.title" class="explanation-step">
        <h3 class="display-type text-xl tracking-wide text-text-primary">{{ paragraph.title }}</h3>
        <p class="mt-3 text-sm leading-relaxed text-text-secondary">{{ paragraph.text }}</p>
      </li>
    </ol>
  </section>
</template>
