<script setup lang="ts">
import { useTween } from './tween'

const props = defineProps<{ value: number | null; format: (value: number) => string }>()
const shown = useTween(() => (props.value === null ? null : [props.value]))
</script>

<template>
  <span class="tabular">{{ shown ? format(shown[0]) : '—' }}</span>
</template>
