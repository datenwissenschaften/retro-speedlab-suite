<script lang="ts" setup>
defineProps<{ eyebrow: string; title: string }>()
</script>

<template>
  <header class="min-w-0">
    <p class="eyebrow ornament-rule mb-4">{{ eyebrow }}</p>
    <h1
      class="display-type max-w-4xl break-words text-4xl leading-[1.08] tracking-wide text-text-primary sm:text-5xl lg:text-6xl"
    >
      {{ title }}
    </h1>
    <div v-if="$slots.illustration" class="page-header-illustrated panel mt-6">
      <div class="page-header-copy text-base leading-relaxed text-text-secondary">
        <slot />
      </div>
      <slot name="illustration" />
    </div>
    <div
      v-else-if="$slots.default"
      :class="$slots.aside ? 'grid items-stretch gap-6 lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.15fr)]' : ''"
      class="mt-6"
    >
      <div
        class="panel flex h-full w-full flex-col justify-center p-4 text-base leading-relaxed text-text-secondary sm:p-6 md:p-7"
      >
        <slot />
      </div>
      <slot name="aside" />
    </div>
  </header>
</template>
