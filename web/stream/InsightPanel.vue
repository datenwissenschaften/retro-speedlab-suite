<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import AgentsList from './AgentsList.vue'
import LogList from './LogList.vue'
import { insightFacts } from './insight'
import { fetchLabRuns } from './liveApi'
import { mergedLog } from './streamLog'
import type { LabRunSummary } from '@shared/types'
import type { Commentary, Critic, LabRun, Questions } from './types'
import type { Speedrun } from '@shared/types'

const props = defineProps<{
  speedrun: Speedrun | null
  lab: LabRun | null
  commentary: Commentary | null
  critic: Critic | null
  questions: Questions | null
  now: Date
}>()

const LAB_RUNS_MS = 300000

const labRuns = ref<LabRunSummary[]>([])
let timer: number | undefined

const loadLabRuns = async () => {
  try {
    labRuns.value = await fetchLabRuns()
  } catch (error) {
    console.error(error)
  }
}

const log = computed(() => mergedLog(props.speedrun?.events ?? [], props.questions?.items ?? []))
const facts = computed(() => insightFacts(props.speedrun, props.critic, labRuns.value))

onMounted(() => {
  loadLabRuns()
  timer = window.setInterval(loadLabRuns, LAB_RUNS_MS)
})
onBeforeUnmount(() => window.clearInterval(timer))
</script>

<template>
  <section class="panel insight-panel">
    <span class="panel-title">The AI at work</span>
    <AgentsList :search="speedrun?.search ?? null" :lab="lab" :commentary="commentary" :now="now" />
    <LogList v-if="log.length" :entries="log" />
    <span v-else class="panel-placeholder">Every find, speed-up and viewer question lands here</span>
    <dl v-if="facts.length" class="insight-facts">
      <div v-for="fact in facts" :key="fact.label">
        <dt>{{ fact.label }}</dt>
        <dd>{{ fact.text }}</dd>
      </div>
    </dl>
  </section>
</template>
