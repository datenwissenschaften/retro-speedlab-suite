<script lang="ts" setup>
import { RouterLink } from 'vue-router'
import { useRequest } from '@/composables/useRequest'
import { gameNumber, runStatus } from '@/games/games'
import { currentGoal } from '@/games/tracker'
import { OUTCOME_LABELS } from '@/lab/stats'
import { speedlabApi } from '@/services/speedlab'
import { reportTitle } from '@shared/time'

const { data: rows, loading, error } = useRequest(null, speedlabApi.getTrackerRows)
</script>

<template>
  <section id="tracker" aria-labelledby="tracker-title" class="space-y-4">
    <p class="eyebrow">In the open</p>
    <h2 id="tracker-title" class="display-type text-2xl tracking-wide text-text-primary md:text-3xl">Tracker</h2>
    <p class="max-w-3xl text-base leading-relaxed text-text-secondary">
      Every game with its design note, where the AI's run stands, what the search works on now and what the latest lab
      run did.
    </p>
    <p v-if="loading" class="text-sm text-text-secondary">Loading the games...</p>
    <p v-else-if="error" class="text-sm text-text-secondary">{{ error }}</p>
    <div v-else-if="rows" class="panel overflow-x-auto p-2 md:p-4">
      <table class="w-full min-w-[56rem] border-collapse text-left text-sm">
        <caption class="sr-only">
          Design note, record, current goal and latest lab run of every game
        </caption>
        <thead>
          <tr class="eyebrow text-primary">
            <th class="p-3" scope="col">Game and design note</th>
            <th class="p-3" scope="col">Record</th>
            <th class="p-3" scope="col">Current goal</th>
            <th class="p-3" scope="col">Latest lab run</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.game.slug" class="border-t border-primary/20 align-top">
            <th class="p-3 font-normal" scope="row">
              <RouterLink :to="{ path: '/progress', query: { game: row.game.slug }, hash: '#run' }" class="font-bold">
                {{ gameNumber(row.game) }} {{ row.game.title }}
              </RouterLink>
              <span class="mt-1 block text-text-secondary">{{ row.game.genre }}. {{ row.game.pitch }}</span>
            </th>
            <td class="p-3 text-text-primary">{{ runStatus(row.game) }}</td>
            <td class="p-3 text-text-secondary">{{ currentGoal(row.speedrun) }}</td>
            <td class="p-3 text-text-secondary">
              <template v-if="row.latestRun">
                {{ reportTitle(row.latestRun.stamp) }} · {{ OUTCOME_LABELS[row.latestRun.outcome] }}
              </template>
              <template v-else>No lab run yet</template>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
