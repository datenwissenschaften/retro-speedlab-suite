<script setup lang="ts">
import { clockTime } from './speedrun'
import { levelsBeaten } from '@shared/speedrun'
import { stopwatch } from '@shared/runtime'
import type { GameSpeedrun } from '@shared/types'

defineProps<{ run: GameSpeedrun | null; liveAt: string | null }>()
</script>

<template>
  <section class="panel intermission-panel" aria-label="Intermission">
    <span class="panel-title">{{ liveAt === null ? 'Intermission' : 'Best runs' }}</span>
    <template v-if="run">
      <strong class="intermission-game">{{ run.game?.title }}</strong>
      <dl class="intermission-facts">
        <div>
          <dt>{{ run.won ? 'Full run' : 'Furthest run' }}</dt>
          <dd class="tabular">{{ stopwatch(run.seconds) }}</dd>
        </div>
        <div>
          <dt>Levels cleared</dt>
          <dd>{{ levelsBeaten(run) }}</dd>
        </div>
        <div>
          <dt>Last report</dt>
          <dd class="tabular">{{ clockTime(run.updated_at) }} UTC</dd>
        </div>
      </dl>
    </template>
    <p v-if="liveAt === null" class="intermission-copy">
      The AI's search is restarting. The stream switches back to the live search by itself as soon as it reports again.
    </p>
    <p v-else class="intermission-copy">
      Replays of verified records while the AI keeps searching off stream. The live search returns at
      {{ clockTime(liveAt) }} UTC.
    </p>
  </section>
</template>
