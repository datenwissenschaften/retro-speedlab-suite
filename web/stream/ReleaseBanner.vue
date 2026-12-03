<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { fetchReleases, newestRelease, releaseBanner, releasedSince, type ReleaseBanner } from './release'

const SHOW_MS = 12000
const POLL_MS = 60000

const queue = ref<ReleaseBanner[]>([])
const shown = ref<ReleaseBanner | null>(null)
let since: string | null = null
let showTimer: number | undefined
let pollTimer: number | undefined

const next = () => {
  shown.value = queue.value.shift() ?? null
  if (shown.value) showTimer = window.setTimeout(next, SHOW_MS)
}

const check = async () => {
  try {
    const releases = await fetchReleases()
    if (since !== null) queue.value.push(...releasedSince(releases, since).map(releaseBanner))
    since = newestRelease(releases, since ?? '')
    if (!shown.value) next()
  } catch (error) {
    console.error('The releases are unavailable', error)
  }
}

onMounted(() => {
  check()
  pollTimer = window.setInterval(check, POLL_MS)
})
onBeforeUnmount(() => {
  window.clearInterval(pollTimer)
  window.clearTimeout(showTimer)
})
</script>

<template>
  <Transition name="fade">
    <div v-if="shown" :key="shown.key" class="release-banner" role="status">
      <span class="release-banner-kicker">{{ shown.kicker }}</span>
      <strong>{{ shown.title }}</strong>
      <span class="release-banner-text">{{ shown.text }}</span>
    </div>
  </Transition>
</template>
