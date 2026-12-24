<script lang="ts" setup>
defineProps<{ label: string }>()
</script>

<template>
  <div :aria-label="`Loading ${label}`" class="loading-state" role="status">
    <img alt="" class="loading-sprite" height="48" src="/images/pixel/sprite-ai.webp" width="48" />
    <p class="pixel-type text-xs uppercase tracking-widest text-secondary">
      Loading<span aria-hidden="true" class="loading-dots"><span>.</span><span>.</span><span>.</span></span>
    </p>
    <span aria-hidden="true" class="loading-bar"><span /></span>
    <p class="text-sm text-text-secondary">Warming up the boiler…</p>
  </div>
</template>
