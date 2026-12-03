<script lang="ts" setup>
import { computed } from 'vue'
import PressSection from './PressSection.vue'
import { useRequest } from '@/composables/useRequest'
import { FACTS } from '@/press/press'
import { liveFacts } from '@/press/liveFacts'
import { speedlabApi } from '@/services/speedlab'

const games = useRequest(null, speedlabApi.getGames)
const boards = useRequest(null, speedlabApi.getHighscores)
const insights = useRequest(null, speedlabApi.getLakehouse)

const numbers = computed(() => liveFacts(games.data.value, boards.data.value, insights.data.value))
const offline = computed(() => [games, boards, insights].some((request) => request.error.value !== null))
</script>

<template>
  <PressSection id="facts" intro="The short version, with live numbers from the lab." title="Facts">
    <dl class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <div v-for="fact in numbers" :key="fact.label" class="border border-primary/30 p-4">
        <dt class="text-xs uppercase tracking-widest text-text-secondary">{{ fact.label }}</dt>
        <dd class="display-type mt-1 text-3xl text-text-primary">{{ fact.value }}</dd>
      </div>
    </dl>
    <p v-if="offline" class="text-sm text-text-secondary">
      Live numbers are taking a break; the facts below stay true.
    </p>
    <dl class="grid gap-x-6 gap-y-3 sm:grid-cols-[max-content_1fr]">
      <template v-for="[label, value] in FACTS" :key="label">
        <dt class="pixel-type text-xs uppercase tracking-wider text-primary sm:pt-1">{{ label }}</dt>
        <dd class="text-text-secondary">{{ value }}</dd>
      </template>
    </dl>
  </PressSection>
</template>
