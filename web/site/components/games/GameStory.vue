<script lang="ts" setup>
import { computed } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import BehindChapter from '@/components/games/BehindChapter.vue'
import GameChapter from '@/components/games/GameChapter.vue'
import FullRun from '@/components/games/FullRun.vue'
import DropoffChapter from '@/components/mining/DropoffChapter.vue'
import HumansChapter from '@/components/mining/HumansChapter.vue'
import MinedChapter from '@/components/mining/MinedChapter.vue'
import RunChapter from '@/components/games/RunChapter.vue'
import SearchChapter from '@/components/search/SearchChapter.vue'
import { useRequest } from '@/composables/useRequest'
import { noRecordYet, openChapter } from '@/games/games'
import type { LabGame } from '@/games/types'
import { noteCount } from '@/learned/knowledge'
import { speedlabApi } from '@/services/speedlab'
import { fullRunVideo } from '@/speedrun/speedrun'

const props = defineProps<{ game: LabGame }>()

const slug = () => props.game.slug
const speedrun = useRequest(slug, speedlabApi.getGameSpeedrun)
const learned = useRequest(slug, speedlabApi.getGameKnowledge)
const labRuns = useRequest(slug, speedlabApi.getGameLabRuns)
const reports = useRequest(slug, speedlabApi.getGameReports)

const requests = [speedrun, learned, labRuns, reports]
const loading = computed(() => requests.some((request) => request.loading.value))
const error = computed(() => requests.find((request) => request.error.value !== null)?.error.value ?? null)

const opened = openChapter(props.game)
const runVideo = computed(() => (speedrun.data.value === null ? null : fullRunVideo(speedrun.data.value)))
const behind = computed(() => {
  const known = learned.data.value
  if (known === null || labRuns.data.value === null) return null
  return labRuns.data.value.length || noteCount(known) || known.sprites.length ? known : null
})
</script>

<template>
  <div class="space-y-4">
    <GameChapter :game="game" :opened="opened === 'game'" />
    <BasePageState v-if="loading" :message="`Loading the run of ${game.title}...`" />
    <BasePageState v-else-if="error" :message="error" />
    <template v-else-if="labRuns.data.value && reports.data.value">
      <FullRun
        v-if="runVideo && speedrun.data.value"
        :game="game.slug"
        :seconds="speedrun.data.value.seconds"
        :version="runVideo"
      />
      <BasePageState v-if="!speedrun.data.value" :message="noRecordYet(game)" />
      <RunChapter
        v-else
        :game="game"
        :lab-runs="labRuns.data.value"
        :opened="opened === 'run'"
        :speedrun="speedrun.data.value"
      />
      <SearchChapter :game="game" :opened="opened === 'search'" />
      <MinedChapter :game="game" :opened="opened === 'mined'" />
      <HumansChapter :game="game" :opened="opened === 'humans'" />
      <DropoffChapter :game="game" :opened="opened === 'dropoff'" />
      <BehindChapter
        v-if="behind"
        :game="game"
        :lab-runs="labRuns.data.value"
        :learned="behind"
        :opened="opened === 'behind'"
        :reports="reports.data.value"
      />
    </template>
  </div>
</template>
