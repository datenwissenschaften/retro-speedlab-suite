<script lang="ts" setup>
import { Gamepad2 } from 'lucide-vue-next'
import { playUrl } from '@/games/games'
import { challengeLeader, winnerLine } from '@/highscores/seasons'
import type { Challenge } from '@shared/highscores'

defineProps<{ challenge: Challenge }>()
const emit = defineEmits<{ play: [game: string] }>()
</script>

<template>
  <section class="panel p-5" aria-labelledby="weekly-challenge">
    <p class="eyebrow mb-2">Weekly challenge · {{ challenge.week }}</p>
    <h2 id="weekly-challenge" class="display-type text-2xl leading-tight text-text-primary">
      {{ challenge.board.title }}
    </h2>
    <p class="mt-2 text-sm text-text-secondary">{{ challengeLeader(challenge) }}</p>
    <p class="mt-1 text-sm text-text-secondary">
      One game a week, every game in turn. The fastest verified run by Sunday 23:59 UTC gets a shout-out on stream and
      in Discord.
    </p>
    <p v-if="challenge.previous" class="mt-1 text-sm text-text-primary">
      Last week {{ winnerLine(challenge.previous) }}
    </p>
    <a
      :href="playUrl(challenge.board.game)"
      class="mt-3 inline-flex min-h-11 items-center gap-2 text-sm font-bold text-secondary no-underline hover:underline"
      rel="noopener noreferrer"
      target="_blank"
      @click="emit('play', challenge.board.game)"
    >
      <Gamepad2 aria-hidden="true" class="h-4 w-4" />
      Take the challenge
    </a>
  </section>
</template>
