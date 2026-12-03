<script setup lang="ts">
import { computed } from 'vue'
import { hunkLine } from './codeHunk'
import type { CodeHunk } from './types'

const props = defineProps<{ code: CodeHunk }>()

const lines = computed(() => props.code.lines.map(hunkLine))
</script>

<template>
  <figure class="code-card">
    <figcaption>
      <span class="code-badge">Claude committed</span>
      <strong>{{ code.commit }}</strong>
      <small>{{ code.file }}</small>
    </figcaption>
    <div class="code-lines">
      <div v-for="(line, index) in lines" :key="index" class="code-line" :class="line.change">
        <b>{{ line.mark }}</b><span v-for="(token, place) in line.tokens" :key="place" :class="`code-${token.kind}`">{{
          token.text
        }}</span>
      </div>
    </div>
  </figure>
</template>
