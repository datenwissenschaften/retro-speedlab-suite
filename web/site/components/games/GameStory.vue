<script lang="ts" setup>
import { computed } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import GameChapter from '@/components/games/GameChapter.vue'
import FullRun from '@/components/games/FullRun.vue'
import DropoffChapter from '@/components/mining/DropoffChapter.vue'
import HumansChapter from '@/components/mining/HumansChapter.vue'
import RunChapter from '@/components/games/RunChapter.vue'
import { useRequest } from '@/composables/useRequest'
import { noRecordYet, openChapter } from '@/games/games'
import type { LabGame } from '@/games/types'
import { speedlabApi } from '@/services/speedlab'
import { fullRunVideo } from '@/speedrun/speedrun'

const props = defineProps<{ game: LabGame }>()

const { data: speedrun, loading, error } = useRequest(() => props.game.slug, speedlabApi.getGameSpeedrun)

const opened = openChapter(props.game)
const runVideo = computed(() => (speedrun.value === null ? null : fullRunVideo(speedrun.value)))
</script>

<template>
  <div class="space-y-4">
    <GameChapter :game="game" :opened="opened === 'game'" />
    <BasePageState v-if="loading" :message="`Loading the run of ${game.title}...`" />
    <BasePageState v-else-if="error" :message="error" />
    <template v-else>
      <FullRun v-if="runVideo && speedrun" :game="game.slug" :seconds="speedrun.seconds" :version="runVideo" />
      <BasePageState v-if="!speedrun" :message="noRecordYet(game)" />
      <RunChapter v-else :game="game" :opened="opened === 'run'" :speedrun="speedrun" />
      <HumansChapter :game="game" :opened="opened === 'humans'" />
      <DropoffChapter :game="game" :opened="opened === 'dropoff'" />
    </template>
  </div>
</template>
