<script lang="ts" setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { X } from 'lucide-vue-next'
import { useLivePlayer } from '@/composables/useLivePlayer'
import { TWITCH_CHANNEL, TWITCH_URL } from '@/channels'
import type { TwitchPlayer, TwitchPlayerConstructor } from '@/types/twitch'

const EMBED_SCRIPT = 'https://player.twitch.tv/js/embed/v1.js'

const { anchor, playing, dismissed } = useLivePlayer()
const screen = ref<HTMLElement | null>(null)
const docked = ref<Record<string, string>>({})
const blocked = ref(false)
let player: TwitchPlayer | null = null
let frame = 0

const mode = computed(() => {
  if (anchor.value) return 'docked'
  return playing.value && !dismissed.value ? 'mini' : 'hidden'
})

const follow = () => {
  if (anchor.value) {
    const rect = anchor.value.getBoundingClientRect()
    docked.value = {
      top: `${rect.top + window.scrollY}px`,
      left: `${rect.left + window.scrollX}px`,
      width: `${rect.width}px`,
      height: `${rect.height}px`,
    }
  }
  frame = window.requestAnimationFrame(follow)
}

const loadEmbed = () =>
  new Promise<TwitchPlayerConstructor | null>((resolve, reject) => {
    if (window.Twitch) return resolve(window.Twitch.Player)
    const script = document.createElement('script')
    script.src = EMBED_SCRIPT
    script.onload = () => (window.Twitch ? resolve(window.Twitch.Player) : reject(new Error('Twitch embed missing')))
    script.onerror = () => resolve(null)
    document.head.appendChild(script)
  })

const start = async () => {
  const Player = await loadEmbed()
  if (!Player) {
    blocked.value = true
    return
  }
  if (!screen.value) return
  player = new Player(screen.value, {
    channel: TWITCH_CHANNEL,
    parent: [window.location.hostname],
    width: '100%',
    height: '100%',
    muted: true,
    autoplay: true,
  })
  player.addEventListener(Player.PLAYING, () => {
    playing.value = true
    dismissed.value = false
  })
  for (const stopped of [Player.PAUSE, Player.ENDED, Player.OFFLINE]) {
    player.addEventListener(stopped, () => {
      playing.value = false
    })
  }
}

const close = () => {
  dismissed.value = true
  player?.pause()
}

onMounted(() => {
  follow()
  start()
})

onBeforeUnmount(() => window.cancelAnimationFrame(frame))
</script>

<template>
  <Teleport to="body">
    <div
      :class="['live-player', `live-player-${mode}`]"
      :style="mode === 'docked' ? docked : undefined"
      :aria-hidden="mode === 'hidden'"
    >
      <div v-if="mode === 'mini'" class="live-player-bar">
        <RouterLink class="pixel-type text-[9px] uppercase tracking-[0.18em] text-secondary no-underline" to="/">
          The run, live
        </RouterLink>
        <button
          aria-label="Close the live stream"
          class="text-text-secondary hover:text-primary"
          type="button"
          @click="close"
        >
          <X class="h-4 w-4" />
        </button>
      </div>
      <div ref="screen" class="live-player-screen" title="RetroSpeedLab live stream">
        <a
          v-if="blocked"
          :href="TWITCH_URL"
          class="flex h-full w-full flex-col items-center justify-center gap-2 text-center no-underline"
          rel="noopener noreferrer"
          target="_blank"
        >
          <span class="text-xs text-text-secondary">This browser blocks the Twitch player.</span>
          <span class="text-xs font-bold uppercase tracking-wider text-secondary">Watch live on Twitch</span>
        </a>
      </div>
    </div>
  </Teleport>
</template>
