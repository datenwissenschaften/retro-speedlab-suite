<script lang="ts" setup>
import { estimateLabel, intervalLabel, judged, metricName, type LabExperiment } from '@shared/experiments'
import { localTime } from '@shared/time'

defineProps<{ experiments: LabExperiment[]; titled: boolean }>()

const MIN_HOURS = 12
</script>

<template>
  <div class="space-y-4">
    <p class="text-sm text-text-secondary">
      Every deployed lab change is an experiment: the searched hours before it against the searched hours after it. A
      change counts as better or worse only when the 95% interval leaves zero and the Holm-adjusted p-value across its
      metrics is at most 0.05; a p-value alone never decides.
    </p>
    <p v-if="!experiments.length" class="text-sm text-text-secondary">No lab experiment has been computed yet.</p>
    <article v-for="experiment in experiments" :key="`${experiment.game}-${experiment.stamp}`" class="panel p-4">
      <p class="text-xs uppercase tracking-widest text-text-secondary">
        <template v-if="titled">{{ experiment.game }} · </template>Lab run {{ experiment.stamp }} · shipped
        {{ localTime(new Date(experiment.changed_at)) }}
      </p>
      <p v-if="!judged(experiment)" class="mt-2 text-sm text-text-primary">
        Not enough data yet: each side needs {{ MIN_HOURS }} searched hours, it has
        {{ experiment.metrics[0].control_n }} before and {{ experiment.metrics[0].treatment_n }} after.
      </p>
      <ul v-else class="mt-2 space-y-2 text-sm">
        <li v-for="metric in experiment.metrics" :key="metric.metric">
          <span class="text-text-primary">{{ metricName(metric.metric) }}:</span>
          <span class="font-bold" :class="metric.verdict === 'better' ? 'text-primary' : 'text-text-secondary'">
            {{ metric.verdict }}</span
          >
          <template v-if="estimateLabel(metric)">
            · {{ estimateLabel(metric) }}
            <template v-if="intervalLabel(metric)">· {{ intervalLabel(metric) }}</template>
            <template v-if="metric.holm_p !== null">· Holm p {{ metric.holm_p.toFixed(3) }}</template>
            <template v-if="metric.bh_p !== null">· BH p {{ metric.bh_p.toFixed(3) }}</template>
          </template>
        </li>
      </ul>
    </article>
  </div>
</template>
