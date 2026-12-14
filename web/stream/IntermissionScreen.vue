<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { bestRunsLine, intermissionLine, releaseReplay, restartReplay, type ReplayVideo } from './intermission'

const props = defineProps<{
  title: string | null
  video: ReplayVideo | null
  loop: boolean
  bestRuns: boolean
  paused: boolean
}>()
const emit = defineEmits<{ ended: [] }>()
const screen = ref<HTMLVideoElement | null>(null)

watch(
  () => props.video?.source,
  () => {
    if (screen.value) releaseReplay(screen.value)
  },
  { flush: 'pre' },
)

defineExpose({
  screen,
  recover: () => {
    if (screen.value) restartReplay(screen.value).catch((error) => console.error(error))
  },
})

const replayAgain = (event: Event) => {
  emit('ended')
  if (event.target instanceof HTMLVideoElement) event.target.play().catch((error) => console.error(error))
}
const kind = computed(() => (props.video ? props.video.kind : null))
const line = computed(() =>
  props.bestRuns ? bestRunsLine(props.title, kind.value) : intermissionLine(props.title, kind.value, props.paused),
)
const kicker = computed(() => (props.bestRuns ? 'Best runs' : 'Intermission'))
const waitingCopy = computed(() =>
  props.bestRuns
    ? 'No game has a stored replay yet. The search keeps going off stream.'
    : `${line.value}. The live search returns here as soon as it reports again.`,
)
</script>

<template>
  <div class="scene-layer intermission-layer">
    <video
      v-if="video"
      ref="screen"
      :key="video.source"
      :src="video.source"
      class="stream-video crt-picture"
      aria-label="The best run so far"
      autoplay
      :loop="loop"
      muted
      playsinline
      @ended="replayAgain"
    ></video>
    <div v-else class="stream-waiting">
      <span class="stream-waiting-kicker">{{ kicker }}</span>
      <strong class="stream-waiting-title">{{ title ?? 'RetroSpeedLab' }}</strong>
      <span class="stream-waiting-copy">{{ waitingCopy }}</span>
    </div>
    <div v-if="video" class="intermission-banner" role="status">
      <span class="intermission-kicker">{{ kicker }}</span>
      <span class="intermission-line">{{ line }}</span>
    </div>
  </div>
</template>
