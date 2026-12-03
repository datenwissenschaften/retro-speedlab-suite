<script setup lang="ts">
import { computed } from 'vue'
import { agentAtWork } from './mood'
import { portrait } from '@shared/art'
import CodeHunkCard from './CodeHunkCard.vue'
import LabTeam from './LabTeam.vue'
import { ACCEPTED, actionLine, labClock, phaseTag } from './labRun'
import type { LabRun } from './types'

const props = defineProps<{ lab: LabRun; now: Date }>()

const agent = computed(() => props.lab.agents[ACCEPTED])
const team = computed(() => props.lab.team ?? [])
const code = computed(() => agent.value?.code ?? null)
const working = computed(() => agentAtWork(team.value))
</script>

<template>
  <div class="lab-scene">
    <header class="lab-scene-head">
      <Transition name="fade" mode="out-in">
        <img :key="working" class="lab-agent" :src="portrait(working) ?? undefined" :alt="working" />
      </Transition>
      <span class="lab-scene-name">
        <strong>{{ team.length ? 'RetroSpeedLab team' : 'Claude' }}</strong>
        <small>{{ labClock(lab, now) }}</small>
      </span>
      <span class="persona-tag">{{ phaseTag(lab) }}</span>
    </header>
    <LabTeam v-if="team.length" class="lab-scene-team" :lab="lab" :team="team" />
    <strong v-else class="lab-scene-action">{{ actionLine(agent?.actions.at(-1)) }}</strong>
    <Transition name="fly" mode="out-in">
      <CodeHunkCard v-if="code" :key="`${code.commit}:${code.file}`" :code="code" />
      <span v-else class="panel-placeholder">The newest commit appears here</span>
    </Transition>
  </div>
</template>
