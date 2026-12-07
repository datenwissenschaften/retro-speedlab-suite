<script lang="ts" setup>
import { computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import BasePageState from '@/components/BasePageState.vue'
import GameStory from '@/components/games/GameStory.vue'
import GameSwitcher from '@/components/games/GameSwitcher.vue'
import TrackerSection from '@/components/games/TrackerSection.vue'
import DevlogSection from '@/components/lab/DevlogSection.vue'
import PageHeader from '@/components/PageHeader.vue'
import { useRequest } from '@/composables/useRequest'
import { gamePageTitle } from '@/games/gamePage'
import { pickedGame } from '@/games/games'
import { setHead } from '@/router/head'
import { speedlabApi } from '@/services/speedlab'

const route = useRoute()
const { data: games, loading, error } = useRequest(null, speedlabApi.getGames)

const requested = computed(() => (typeof route.params.id === 'string' ? route.params.id : null))
const game = computed(() => (games.value ? pickedGame(games.value, requested.value) : null))

watch([game, () => route.fullPath], ([shown]) => {
  if (shown && requested.value) setHead(gamePageTitle(shown), shown.pitch)
})
</script>

<template>
  <div class="space-y-8">
    <PageHeader eyebrow="The run" title="Pick a game, follow its run" />
    <p class="-mt-4 max-w-3xl text-base leading-relaxed text-text-secondary">
      The AI speedruns several RetroSpeedLab24 games at once from power-on, and the stream shows one of them. Pick a
      game to follow its story; below it, the tracker and the devlog follow every game at once.
    </p>

    <div id="run" class="space-y-8">
      <BasePageState v-if="loading" message="Loading the games..." />
      <BasePageState v-else-if="error" :message="error" />
      <section v-else-if="!games || !games.length" class="panel p-8 text-center md:p-10">
        <p class="eyebrow">No game yet</p>
        <p class="display-type mt-3 text-2xl tracking-wide text-text-primary">
          The first RetroSpeedLab24 game is not out yet.
        </p>
      </section>

      <template v-else>
        <GameSwitcher :games="games" :selected="game?.slug ?? null" />
        <GameStory v-if="game" :key="game.slug" :game="game" />
        <section v-else class="panel p-8 text-center md:p-10">
          <p class="eyebrow">Unknown game</p>
          <p class="display-type mt-3 text-2xl tracking-wide text-text-primary">
            No RetroSpeedLab24 game is called “{{ requested }}”. Pick one above.
          </p>
        </section>
      </template>
    </div>

    <TrackerSection />
    <DevlogSection />
  </div>
</template>
