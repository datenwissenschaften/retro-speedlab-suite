<script setup lang="ts">
import { handoffLine, memberLine, memberName, recentHandoffs } from './labTeam'
import type { LabRun, TeamMember } from './types'

defineProps<{ lab: LabRun; team: TeamMember[] }>()
</script>

<template>
  <div class="team">
    <ol class="team-list">
      <li v-for="member in team" :key="member.name" :class="member.state">
        <i></i><strong>{{ memberName(member) }}</strong>
        <Transition name="fade" mode="out-in">
          <span :key="memberLine(member)">{{ memberLine(member) }}</span>
        </Transition>
      </li>
    </ol>
    <TransitionGroup tag="ol" name="handoff" class="handoffs">
      <li v-for="handoff in recentHandoffs(lab)" :key="`${handoff.at}:${handoff.to}`">
        <i class="handoff-arrow"></i>{{ handoffLine(handoff) }}
      </li>
    </TransitionGroup>
  </div>
</template>
