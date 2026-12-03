<script lang="ts" setup>
import { computed, ref } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import HighscoreBoards from '@/components/HighscoreBoards.vue'
import { useRequest } from '@/composables/useRequest'
import { seasonLabel } from '@/highscores/seasons'
import { speedlabApi } from '@/services/speedlab'

const props = defineProps<{ seasons: string[]; liveGame: string | null }>()
const emit = defineEmits<{ play: [game: string]; share: [game: string] }>()
const chosen = ref<string | null>(null)
const shown = computed(() => chosen.value ?? props.seasons[0])
const { data: season, loading, error } = useRequest(shown, speedlabApi.getSeason)
</script>

<template>
  <section class="space-y-4" aria-labelledby="season-boards">
    <h2 id="season-boards" class="display-type text-2xl text-text-primary">Season {{ seasonLabel(shown) }}</h2>
    <p class="max-w-3xl text-sm leading-relaxed text-text-secondary">
      Each month is a season: every human's fastest verified run of the month against the AI's record. A new season
      starts on the 1st at 00:00 UTC; finished seasons stay here.
    </p>
    <label class="block text-xs uppercase tracking-widest text-text-secondary" for="season-choice">Season</label>
    <select
      id="season-choice"
      :value="shown"
      class="min-h-11 border border-primary/40 bg-transparent px-3 font-mono text-sm text-text-primary"
      @change="chosen = ($event.target as HTMLSelectElement).value"
    >
      <option v-for="name in seasons" :key="name" :value="name">{{ seasonLabel(name) }}</option>
    </select>
    <BasePageState v-if="loading" message="Loading the season..." />
    <BasePageState v-else-if="error" :message="error" />
    <HighscoreBoards
      v-else-if="season"
      :boards="season.boards"
      :live-game="liveGame"
      @play="(game) => emit('play', game)"
      @share="(game) => emit('share', game)"
    />
  </section>
</template>
