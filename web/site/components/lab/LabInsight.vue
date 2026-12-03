<script lang="ts" setup>
import { Sparkles } from 'lucide-vue-next'
import { useRequest } from '@/composables/useRequest'
import type { LabGame } from '@/games/types'
import { speedlabApi } from '@/services/speedlab'

const props = defineProps<{ game: LabGame }>()

const { data: insight } = useRequest(() => props.game.slug, speedlabApi.getGameInsight)
</script>

<template>
  <section v-if="insight" aria-labelledby="insight-title" class="panel p-6 md:p-7">
    <h2 id="insight-title" class="eyebrow flex items-center gap-2 text-primary">
      <Sparkles aria-hidden="true" class="h-4 w-4" />
      What the numbers say
    </h2>
    <ul class="mt-4 space-y-3 text-base leading-relaxed text-text-primary">
      <li
        v-for="(line, index) in insight.lines"
        :key="line"
        :style="{ animationDelay: `${200 + index * 450}ms` }"
        class="insight-line"
      >
        {{ line }}
      </li>
    </ul>
    <p class="mt-4 text-xs text-text-secondary">
      Written by Claude from the numbers of all {{ insight.runs }} lab runs on {{ game.title }}.
    </p>
  </section>
</template>
