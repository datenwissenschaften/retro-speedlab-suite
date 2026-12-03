<script lang="ts" setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { ASK_ORIGIN } from './origin'
import { MUSIC_VOLUME, musicWanted, rememberMusic } from './music'

const LOOP = `${ASK_ORIGIN}/oracle-in-the-jar.mp3`

const props = defineProps<{ open: boolean }>()

const playing = ref(false)
let audio: HTMLAudioElement | null = null

function play(): void {
  if (audio === null) {
    audio = new Audio(LOOP)
    audio.loop = true
    audio.volume = MUSIC_VOLUME
  }
  playing.value = true
  audio.play().catch(() => {
    // The browser may refuse until the visitor clicks; the speaker then shows the music as off.
    playing.value = false
  })
}

function stop(): void {
  playing.value = false
  audio?.pause()
}

function toggle(): void {
  rememberMusic(window.localStorage, !playing.value)
  if (playing.value) stop()
  else play()
}

watch(
  () => props.open,
  (open) => {
    if (!open) stop()
    else if (musicWanted(window.localStorage)) play()
  },
  { immediate: true },
)
onBeforeUnmount(stop)
</script>

<template>
  <button
    :aria-pressed="playing"
    :title="playing ? 'Music off' : 'Music on'"
    aria-label="Music"
    class="speaker"
    type="button"
    @click="toggle"
  >
    <svg aria-hidden="true" height="22" shape-rendering="crispEdges" viewBox="0 0 10 10" width="22">
      <path d="M1 4h2v2H1zM3 3h1v4H3zM4 2h1v6H4zM5 1h1v8H5z" fill="currentColor" />
      <path v-if="playing" d="M7 3h1v1H7zM7 6h1v1H7zM8 4h1v2H8z" fill="currentColor" />
      <path v-else d="M7 3h1v1H7zM9 3h1v1H9zM8 4h1v2H8zM7 6h1v1H7zM9 6h1v1H9z" fill="currentColor" />
    </svg>
  </button>
</template>
