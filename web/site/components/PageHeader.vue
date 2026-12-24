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
    <div v-else-if="$slots.default" class="dialogue panel mt-6">
      <img alt="" class="dialogue-portrait" height="64" src="/images/pixel/sprite-ai.webp" width="64" />
      <div class="min-w-0 flex-1 text-base leading-relaxed text-text-secondary">
        <slot />
      </div>
    </div>
  </header>
</template>
