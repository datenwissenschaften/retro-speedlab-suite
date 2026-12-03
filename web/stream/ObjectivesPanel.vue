<script setup lang="ts">
import { computed } from 'vue'
import { objectives } from './speedrun'
import type { Speedrun } from '@shared/types'

const props = defineProps<{ speedrun: Speedrun | null }>()

const rows = computed(() => (props.speedrun ? objectives(props.speedrun) : []))
</script>

<template>
  <section class="panel objectives-panel">
    <span class="panel-title">Objectives</span>
    <ol v-if="rows.length" class="objectives-list">
      <li v-for="row in rows" :key="row.label" :class="row.label.toLowerCase()">
        <b>{{ row.label }}</b>
        <Transition name="objective" mode="out-in">
          <span :key="row.text" class="objective-text">{{ row.text }}</span>
        </Transition>
      </li>
    </ol>
    <span v-else class="panel-placeholder">Objectives appear with the run</span>
  </section>
</template>
