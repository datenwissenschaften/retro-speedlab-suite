<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { fetchLive } from './liveApi'
import { fmt, plural } from '@shared/naming'
import type { StreamEvent, StreamEvents } from './types'

const REFRESH_MS = 60000
const events = ref<StreamEvents | null>(null)
let timer: number | undefined

const load = async () => {
  try {
    events.value = (await fetchLive<StreamEvents>('stream-events', 'no-store', 'json')).data
  } catch {
    events.value = null
  }
}

const withAmount = (event: StreamEvent | null, unit: string) =>
  event === null ? '—' : `${event.name} · ${fmt(event.amount, 0)} ${plural(event.amount, unit)}`

const rows = computed(() => {
  const current = events.value
  if (current === null) return []
  return [
    { label: 'New follower', value: current.follower ?? '—' },
    { label: 'New subscriber', value: current.subscriber ?? '—' },
    { label: 'Last raid', value: withAmount(current.raid, 'viewer') },
    { label: 'Last cheer', value: withAmount(current.cheer, 'bit') },
    { label: 'Followers', value: fmt(current.followers, 0) },
    { label: 'Subscribers', value: fmt(current.subscribers, 0) },
  ]
})

onMounted(() => {
  load()
  timer = window.setInterval(load, REFRESH_MS)
})
onBeforeUnmount(() => window.clearInterval(timer))
</script>

<template>
  <section class="panel events-panel">
    <span class="panel-title">On the channel</span>
    <dl v-if="rows.length" class="events-grid">
      <div v-for="row in rows" :key="row.label">
        <dt>{{ row.label }}</dt>
        <dd>{{ row.value }}</dd>
      </div>
    </dl>
    <span v-else class="panel-placeholder">Connecting to Twitch</span>
  </section>
</template>
