<script lang="ts" setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { Radio } from 'lucide-vue-next'
import { useLivePlayer } from '@/composables/useLivePlayer'
import { TWITCH_URL } from '@/channels'
import { track } from '@/tracking/analytics'

const { anchor } = useLivePlayer()
const screen = ref<HTMLElement | null>(null)

onMounted(() => {
  anchor.value = screen.value
})

onBeforeUnmount(() => {
  anchor.value = null
})
</script>

<template>
  <section class="panel flex flex-col justify-center p-4 md:p-5">
    <div class="mb-4 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-b border-primary/30 pb-3">
      <h2
        class="flex items-center gap-2 whitespace-nowrap text-xs font-bold uppercase tracking-[0.2em] text-text-primary"
      >
        <Radio aria-hidden="true" class="h-4 w-4 animate-pulse text-secondary" />
        The run, live
      </h2>
      <a
        :href="TWITCH_URL"
        class="inline-flex min-h-11 items-center text-xs font-bold uppercase tracking-wider text-secondary no-underline hover:underline"
        rel="noopener noreferrer"
        target="_blank"
        @click="track('twitch-click', { source: 'live-stream' })"
      >
        Open on Twitch
      </a>
    </div>
    <div
      ref="screen"
      class="broadcast-screen aspect-video w-full overflow-hidden border border-primary/40 bg-black shadow-[0_0_35px_rgba(97,231,207,0.08)]"
    />
    <div
      class="pixel-type mt-3 flex items-center justify-between text-[9px] uppercase tracking-wider text-text-secondary"
    >
      <span>Signal 01 · Twitch relay</span>
      <span aria-hidden="true" class="signal-bars">
        <span v-for="index in 7" :key="index" />
      </span>
    </div>
  </section>
</template>
