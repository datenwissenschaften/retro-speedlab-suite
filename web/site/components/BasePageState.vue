<script lang="ts" setup>
defineProps<{
  message: string
}>()
</script>

<template>
  <div class="py-20 text-center text-text-secondary">
    {{ message }}
  </div>
</template>
