<script lang="ts" setup>
import LabExperiments from '@/components/data/LabExperiments.vue'
import { useRequest } from '@/composables/useRequest'
import { speedlabApi } from '@/services/speedlab'

const props = defineProps<{ game: string }>()

const { data: experiments } = useRequest(() => props.game, speedlabApi.getGameExperiments)
</script>

<template>
  <section v-if="experiments && experiments.length" class="space-y-3">
    <h3 class="display-type text-xl tracking-wide text-text-primary">Did the lab's changes help?</h3>
    <LabExperiments :experiments="experiments" :titled="false" />
  </section>
</template>
