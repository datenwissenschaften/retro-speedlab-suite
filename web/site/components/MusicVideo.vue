<script lang="ts" setup>
import { TRAILER_EMBED } from '@/home/trailer'
</script>

<template>
  <iframe
    :src="TRAILER_EMBED"
    allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; web-share"
    allowfullscreen
    class="panel aspect-video w-full"
    loading="lazy"
    referrerpolicy="strict-origin-when-cross-origin"
    title="RetroSpeedLab music video"
  />
</template>
