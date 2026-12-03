<script setup lang="ts">
import { computed } from 'vue'
import { phaseTag } from './labRun'
import { memberName } from './labTeam'
import { compactNumber } from './liveSearch'
import type { Commentary, LabRun } from './types'
import type { Search } from '@shared/types'

const props = defineProps<{ search: Search | null; lab: LabRun | null; commentary: Commentary | null; now: Date }>()

const SPEAKING_MS = 60000
const workers = computed(() => props.search?.workers ?? [])
const most = computed(() => Math.max(1, ...workers.value.map((worker) => worker.cells)))
const speaking = computed(() => {
  const latest = props.commentary?.lines.at(-1)
  return latest ? props.now.getTime() - new Date(latest.at).getTime() < SPEAKING_MS : false
})
</script>

<template>
  <div class="agents">
    <div class="agent-row" :class="{ busy: speaking }">
      <i></i><strong>The AI · voice</strong><span>{{ speaking ? 'Talking' : 'Watching' }}</span>
    </div>
    <div v-if="lab" class="agent-row claude busy">
      <i></i><strong>RetroSpeedLab team</strong><span>{{ phaseTag(lab) }}</span>
    </div>
    <ol v-if="lab?.team?.length" class="team-chips">
      <li v-for="member in lab.team" :key="member.name" :class="member.state">{{ memberName(member) }}</li>
    </ol>
    <div class="agent-row" :class="{ busy: workers.length }">
      <i></i><strong>Search workers</strong><span>{{ workers.length ? `${workers.length} exploring` : 'Idle' }}</span>
    </div>
    <ol v-if="workers.length" class="worker-sparks">
      <li v-for="worker in workers" :key="worker.seed" :class="{ found: worker.best_frames !== null }">
        <i :style="{ transform: `scaleY(${worker.cells / most})` }"></i>
        <small>{{ compactNumber(worker.cells) }}</small>
      </li>
    </ol>
  </div>
</template>
