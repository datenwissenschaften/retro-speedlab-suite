<script lang="ts" setup>
import { computed, ref } from 'vue'
import BasePageState from '@/components/BasePageState.vue'
import LabTimeline from '@/components/lab/LabTimeline.vue'
import { useRequest } from '@/composables/useRequest'
import { OUTCOME_LABELS, progressLine, reportOf } from '@/lab/stats'
import type { LabRunSummary } from '@shared/types'
import { speedlabApi } from '@/services/speedlab'
import type { Report } from '@/types/domain'
import { localTime, stampDate } from '@shared/time'

const props = defineProps<{ runs: LabRunSummary[]; reports: Report[] }>()

const PAGE_RUNS = 12
const shownCount = ref(PAGE_RUNS)
const shown = computed(() => props.runs.slice(0, shownCount.value))
const report = (run: LabRunSummary) => reportOf(run, props.reports)
const headline = (run: LabRunSummary) => report(run)?.headline ?? OUTCOME_LABELS[run.outcome]
const when = (stamp: string) => localTime(stampDate(stamp))

const selected = ref<LabRunSummary | null>(props.runs[0] ?? null)
const selectedReport = computed(() => (selected.value === null ? null : report(selected.value)))
const { data: run, loading } = useRequest(
  () => selected.value,
  (summary) => (summary === null ? Promise.resolve(null) : speedlabApi.getLabRun(summary.game, summary.stamp)),
)
</script>

<template>
  <div class="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.4fr)]">
    <div class="space-y-3">
      <ol class="panel divide-y divide-primary/20">
        <li v-for="item in shown" :key="item.stamp">
          <button
            :aria-pressed="selected?.stamp === item.stamp"
            :class="selected?.stamp === item.stamp ? 'bg-primary/10' : 'hover:bg-primary/5'"
            class="flex w-full items-start gap-3 px-4 py-3 text-left transition-colors"
            type="button"
            @click="selected = item"
          >
            <span :class="`outcome-swatch outcome-${item.outcome} mt-1.5 shrink-0`" aria-hidden="true" />
            <span class="min-w-0">
              <span class="block text-sm font-bold text-text-primary">{{ headline(item) }}</span>
              <span class="block text-xs text-text-secondary">
                {{ when(item.stamp) }} · {{ OUTCOME_LABELS[item.outcome] }} · {{ Math.round(item.minutes) }} min
              </span>
            </span>
          </button>
        </li>
      </ol>
      <button
        v-if="shownCount < runs.length"
        class="min-h-11 text-sm font-bold text-secondary hover:underline"
        type="button"
        @click="shownCount += PAGE_RUNS"
      >
        Show older runs ({{ runs.length - shownCount }} more)
      </button>
    </div>

    <section class="panel p-5 md:p-6" aria-live="polite">
      <BasePageState v-if="loading" message="Loading the run..." />
      <template v-else-if="run">
        <p class="eyebrow text-primary">
          Lab run · {{ when(run.stamp) }} · {{ OUTCOME_LABELS[run.outcome] }} · {{ Math.round(run.minutes) }} min
        </p>
        <h3 class="display-type mt-2 text-xl tracking-wide text-text-primary">{{ headline(run) }}</h3>
        <ul v-if="selectedReport" class="mt-3 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-text-secondary">
          <li v-for="line in selectedReport.lines" :key="line">{{ line }}</li>
        </ul>
        <p class="mt-3 text-sm font-bold text-text-primary">{{ progressLine(run.progress) }}</p>
        <p class="eyebrow mt-6 text-primary">Who worked when</p>
        <p class="mt-1 text-sm text-text-secondary">
          Claude Code and every subagent it called, minute by minute: {{ run.turns }} model turns,
          {{ run.timeline.blocks.length }} tool calls and {{ run.commits }} commits.
        </p>
        <LabTimeline :timeline="run.timeline" class="mt-4" />
      </template>
    </section>
  </div>
</template>
