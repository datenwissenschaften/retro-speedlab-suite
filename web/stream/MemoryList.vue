<script setup lang="ts">
import TweenNumber from '@shared/TweenNumber.vue'
import { wholeNumber } from './liveSearch'

const TWO_COLUMN_LIMIT = 6

defineProps<{ values: Record<string, number> }>()
</script>

<template>
  <dl :class="['memory', 'memory-group', { 'memory-crowded': Object.keys(values).length > TWO_COLUMN_LIMIT }]">
    <div v-for="(value, label) in values" :key="label">
      <dt>{{ label }}</dt>
      <dd>
        <i :key="value" class="memory-flash"></i>
        <TweenNumber :value="value" :format="wholeNumber" />
      </dd>
    </div>
  </dl>
</template>
