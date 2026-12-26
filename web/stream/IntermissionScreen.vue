<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import {
  bestRunsLine,
  intermissionLine,
  onScreen,
  releaseReplay,
  restartReplay,
  storyLine,
  type ReplayVideo,
} from './intermission'

const props = defineProps<{
  title: string | null
  video: ReplayVideo | null
  story: string | null
  loop: boolean
  bestRuns: boolean
  paused: boolean
}>()
const emit = defineEmits<{ ended: [] }>()
const screen = ref<HTMLVideoElement | null>(null)
const telling = ref(props.story !== null)

watch(
  () => props.video?.source,
  () => {
    if (screen.value) releaseReplay(screen.value)
    telling.value = props.story !== null
  },
  { flush: 'pre' },
)
const source = computed(() => (props.video ? onScreen(props.video, props.story, telling.value) : null))

defineExpose({
  screen,
  recover: () => {
    if (screen.value) restartReplay(screen.value).catch((error) => console.error(error))
  },
})

const replayAgain = (event: Event) => {
  if (telling.value) {
    telling.value = false
    return
  }
  emit('ended')
  if (event.target instanceof HTMLVideoElement) event.target.play().catch((error) => console.error(error))
}
// a story clip that fails to load gives the screen back to the run instead of a frozen picture
const skipStory = () => {
  telling.value = false
}
const kind = computed(() => (props.video ? props.video.kind : null))
const storyTold = computed(() => source.value !== null && source.value === props.story)
const line = computed(() => {
  if (storyTold.value) return storyLine(props.title)
  return props.bestRuns
    ? bestRunsLine(props.title, kind.value)
    : intermissionLine(props.title, kind.value, props.paused)
})
const kicker = computed(() => {
  if (storyTold.value) return 'Story'
  return props.bestRuns ? 'Best runs' : 'Intermission'
})
const waitingCopy = computed(() =>
  props.bestRuns
    ? 'No game has a stored replay yet. The search keeps going off stream.'
    : `${line.value}. The live search returns here as soon as it reports again.`,
)
</script>

<template>
  <div class="scene-layer intermission-layer">
    <video
      v-if="source"
      ref="screen"
      :key="source"
      :src="source"
      class="stream-video crt-picture"
      :aria-label="storyTold ? 'The story intro' : 'The best run so far'"
      autoplay
      :loop="loop && !storyTold"
      muted
      playsinline
      @ended="replayAgain"
      @error="skipStory"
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
