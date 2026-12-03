<script lang="ts" setup>
import { computed } from 'vue'
import GameExperiments from '@/components/data/GameExperiments.vue'
import CreatureCard from '@/components/learned/CreatureCard.vue'
import LevelGoals from '@/components/learned/LevelGoals.vue'
import RamValues from '@/components/learned/RamValues.vue'
import SpriteGallery from '@/components/learned/SpriteGallery.vue'
import LabInsight from '@/components/lab/LabInsight.vue'
import LabJournal from '@/components/lab/LabJournal.vue'
import LabTiles from '@/components/lab/LabTiles.vue'
import StoryChapter from '@/components/games/StoryChapter.vue'
import { behindLine } from '@/games/games'
import type { LabGame } from '@/games/types'
import type { LabRunSummary } from '@shared/types'
import { creatures, noteCount } from '@/learned/knowledge'
import type { Learned } from '@/learned/types'
import type { Report } from '@/types/domain'

const props = defineProps<{
  game: LabGame
  labRuns: LabRunSummary[]
  reports: Report[]
  learned: Learned
  opened: boolean
}>()

const notes = computed(() => noteCount(props.learned))
const cast = computed(() => creatures(props.learned))
</script>

<template>
  <StoryChapter :game="game.slug" :number="7" :opened="opened" chapter="behind" title="Behind the run">
    <template #summary>
      <span class="display-type mt-1 block text-xl leading-tight text-text-primary md:text-2xl">
        {{ behindLine(labRuns.length, notes, learned.sprites.length) }}
      </span>
    </template>
    <div class="space-y-8">
      <section v-if="labRuns.length" class="space-y-4">
        <div class="space-y-1">
          <h3 class="display-type text-xl tracking-wide text-text-primary">Lab runs</h3>
          <p class="text-sm text-text-secondary">
            When the search got stuck, Claude Code worked on the game's speedrun code. Pick a run to read what it found
            and whether the search moved on. Times are in your time zone.
          </p>
        </div>
        <LabInsight :game="game" />
        <LabTiles :runs="labRuns" />
        <LabJournal :reports="reports" :runs="labRuns" />
        <GameExperiments :game="game.slug" />
      </section>

      <section v-if="notes" class="space-y-4">
        <h3 class="display-type text-xl tracking-wide text-text-primary">Notes on {{ game.title }}</h3>
        <CreatureCard v-if="cast.player" :creature="cast.player" label="Player" />
        <div v-if="cast.enemies.length || cast.powerups.length" class="grid gap-4 md:grid-cols-2">
          <CreatureCard v-for="enemy in cast.enemies" :key="enemy.name" :creature="enemy" label="Met in" />
          <CreatureCard v-for="powerup in cast.powerups" :key="powerup.name" :creature="powerup" label="Effect" />
        </div>
        <ol v-if="learned.knowledge.mechanics.length" class="grid gap-4 md:grid-cols-2">
          <li v-for="mechanic in learned.knowledge.mechanics" :key="mechanic.title" class="panel min-w-0 p-5">
            <p class="display-type break-words text-lg tracking-wide text-text-primary">{{ mechanic.title }}</p>
            <p class="mt-2 text-sm leading-relaxed text-text-secondary">{{ mechanic.text }}</p>
          </li>
        </ol>
        <LevelGoals v-if="learned.knowledge.levels.length" :levels="learned.knowledge.levels" />
        <RamValues v-if="learned.knowledge.ram.length" :values="learned.knowledge.ram" />
      </section>

      <SpriteGallery v-if="learned.sprites.length" :sprites="learned.sprites" />
    </div>
  </StoryChapter>
</template>
