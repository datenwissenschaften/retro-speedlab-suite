<script lang="ts" setup>
import { cell, type QueryShown } from './ask'

defineProps<{ query: QueryShown }>()
</script>

<template>
  <details class="card sql">
    <summary><span class="glyph" aria-hidden="true">&gt;_</span> The query behind it</summary>
    <pre><code>{{ query.sql }}</code></pre>
    <div class="rows">
      <table>
        <thead>
          <tr>
            <th v-for="column in query.columns" :key="column">{{ column }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in query.rows" :key="index">
            <td v-for="(value, column) in row" :key="column">{{ cell(value) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-if="query.truncated" class="note">Only the first rows are shown.</p>
  </details>
</template>

<style scoped src="./cards.css"></style>
