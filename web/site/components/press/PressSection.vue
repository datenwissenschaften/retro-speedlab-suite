<script lang="ts" setup>
defineProps<{ id: string; title: string; intro: string }>()
</script>

<template>
  <section :aria-labelledby="`${id}-title`" class="panel space-y-5 p-6 md:p-8">
    <div class="space-y-2">
      <h2 :id="`${id}-title`" class="section-title">{{ title }}</h2>
      <p class="max-w-3xl text-text-secondary">{{ intro }}</p>
    </div>
    <slot />
  </section>
</template>
