<script lang="ts" setup>
import { RouterLink } from 'vue-router'
import { ArrowRight } from 'lucide-vue-next'

defineProps<{ to: string; title: string; text: string }>()
</script>

<template>
  <RouterLink :to="to" class="group block no-underline">
    <section class="panel card-lift flex items-center justify-between gap-6 p-6 md:p-8">
      <div>
        <p class="eyebrow text-primary">Next</p>
        <h2 class="display-type mt-2 text-2xl tracking-wide text-text-primary md:text-3xl">{{ title }}</h2>
        <p class="mt-2 text-sm leading-relaxed text-text-secondary">{{ text }}</p>
      </div>
      <ArrowRight
        aria-hidden="true"
        class="h-8 w-8 shrink-0 text-secondary transition-transform duration-200 group-hover:translate-x-1"
      />
    </section>
  </RouterLink>
</template>
