<script lang="ts" setup>
import { computed } from 'vue'
import TweenNumber from '@shared/TweenNumber.vue'
import { useRequest } from '@/composables/useRequest'
import { vViewOnce } from '@/engagement/viewOnce'
import { homepageNumbers } from '@/data/live'
import { savedSinceFirstClears, shippedChanges, wonGames } from '@/data/insights'
import { numberLabel, sourceName } from '@shared/lake'
import { speedlabApi } from '@/services/speedlab'

const emit = defineEmits<{ view: [] }>()

const { data: insights } = useRequest(null, speedlabApi.getLakehouse)
const { data: platform } = useRequest(null, speedlabApi.getPlatform)

const games = computed(() => insights.value?.games ?? [])
const sources = computed(() => (platform.value ? homepageNumbers(platform.value.source_numbers) : []))
const whole = (value: number) => Math.round(value).toLocaleString('en')
const tenths = (value: number) => value.toFixed(1)
const numbers = computed(() => [
  { label: `Games beaten of ${games.value.length} searched`, value: wonGames(games.value), format: whole },
  {
    label: 'Seconds trimmed since the first clears',
    value: savedSinceFirstClears(games.value),
    format: tenths,
  },
  { label: 'Lab changes shipped', value: shippedChanges(games.value), format: whole },
])
</script>

<template>
  <section v-if="games.length" v-view-once="() => emit('view')" aria-labelledby="spark-title" class="panel p-6 md:p-8">
    <h2 id="spark-title" class="eyebrow">Game insights, updated hourly</h2>
    <dl class="mt-4 grid grid-cols-1 gap-x-6 gap-y-5 sm:grid-cols-3">
      <div v-for="number in numbers" :key="number.label">
        <dt class="text-xs uppercase tracking-widest text-text-secondary">{{ number.label }}</dt>
        <dd class="display-type mt-1 text-3xl text-text-primary tabular-nums">
          <TweenNumber :format="number.format" :value="number.value" />
        </dd>
      </div>
    </dl>
    <dl
      v-if="sources.length"
      class="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-primary/20 pt-4 sm:grid-cols-4"
    >
      <div v-for="number in sources" :key="`${number.source}-${number.metric}`">
        <dt class="text-xs uppercase tracking-widest text-text-secondary">
          {{ sourceName(number.source) }} · {{ number.label }}
        </dt>
        <dd class="display-type mt-1 text-xl text-text-primary tabular-nums">{{ numberLabel(number) }}</dd>
        <dd class="text-xs text-text-secondary">{{ number.window }}</dd>
      </div>
    </dl>
  </section>
</template>
