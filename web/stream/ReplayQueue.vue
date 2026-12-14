<script setup lang="ts">
import { queuedResult, type QueuedReplay } from './replayQueue'

defineProps<{ replays: QueuedReplay[] }>()
</script>

<template>
  <section v-if="replays.length > 0" class="panel replay-queue" aria-label="Next replays">
    <span class="panel-title">Next replays · AI best</span>
    <ol class="replay-queue-list">
      <li v-for="replay in replays" :key="replay.slug">
        <span class="replay-queue-game">{{ replay.title }}</span>
        <span class="replay-queue-result tabular">{{ queuedResult(replay.run) }}</span>
      </li>
    </ol>
  </section>
</template>
