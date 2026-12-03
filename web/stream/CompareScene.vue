<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { wholeNumber } from './liveSearch'
import { plural, words } from '@shared/naming'
import type { CompareClip } from './types'

const PLAYS = 2

const frameCount = (frames: number) => `${wholeNumber(frames)} ${plural(frames, 'frame')}`

const props = defineProps<{ clip: CompareClip }>()
const emit = defineEmits<{ done: [] }>()

const video = ref<HTMLVideoElement | null>(null)
let played = 0
let over = false

const end = () => {
  if (over) return
  over = true
  emit('done')
}

const start = (element: HTMLVideoElement) => element.play().catch(end)

const finish = () => {
  played += 1
  const element = video.value as HTMLVideoElement
  if (played >= PLAYS) return end()
  element.currentTime = 0
  start(element)
}

onMounted(() => {
  const element = video.value as HTMLVideoElement
  element.addEventListener('ended', finish)
  element.addEventListener('error', end)
  element.src = props.clip.source
  start(element)
})
</script>

<template>
  <div class="clip-scene">
    <strong class="clip-title">Faster into {{ words(clip.compare.state) }}</strong>
    <video ref="video" class="clip-video" aria-label="The old and the new piece side by side" muted playsinline></video>
    <div class="compare-labels">
      <span>Before · {{ frameCount(clip.compare.before_frames) }}</span>
      <span class="gain"
        >After · {{ frameCount(clip.compare.after_frames) }} · −{{
          frameCount(clip.compare.before_frames - clip.compare.after_frames)
        }}</span
      >
    </div>
  </div>
</template>
