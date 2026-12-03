<script lang="ts" setup>
defineProps<{
  src: string
  alt: string
  loading: 'eager' | 'lazy'
}>()
</script>

<template>
  <figure class="page-picture">
    <div aria-hidden="true" class="page-picture-orbit" />
    <img :alt="alt" :loading="loading" :src="src" class="page-picture-image" decoding="async" />
    <span aria-hidden="true" class="page-picture-spark page-picture-spark-one" />
    <span aria-hidden="true" class="page-picture-spark page-picture-spark-two" />
  </figure>
</template>
