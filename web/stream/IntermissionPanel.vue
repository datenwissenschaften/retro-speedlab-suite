<script setup lang="ts">
import { clockTime } from './speedrun'
import { levelsBeaten } from '@shared/speedrun'
import { stopwatch } from '@shared/runtime'
import type { GameSpeedrun } from '@shared/types'
import { challenge } from './highscore'
import { intermissionCopy, type GameEntry } from './intermission'

defineProps<{ run: GameSpeedrun | null; game: GameEntry | null; liveAt: string | null; paused: boolean }>()
</script>

<template>
  <section class="panel intermission-panel" aria-label="Intermission">
    <span class="panel-title">{{ liveAt === null ? 'Intermission' : 'Best runs' }}</span>
    <template v-if="run">
      <strong class="intermission-game">{{ run.game?.title }}</strong>
      <p v-if="game" class="intermission-pitch">{{ game.pitch }}</p>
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
      <div v-if="game" class="intermission-challenge">
        <span class="intermission-challenge-kicker">{{ challenge(game.title, run.won).kicker }}</span>
        <strong v-if="run.won" class="intermission-challenge-time tabular">{{ stopwatch(run.seconds) }}</strong>
        <span class="intermission-challenge-line">{{ challenge(game.title, run.won).line }}</span>
      </div>
    </template>
    <p v-if="liveAt === null" class="intermission-copy">{{ intermissionCopy(paused) }}</p>
    <p v-else class="intermission-copy">
      Replays of verified records while the AI keeps searching off stream. The live search returns at
      {{ clockTime(liveAt) }} UTC.
    </p>
  </section>
</template>
