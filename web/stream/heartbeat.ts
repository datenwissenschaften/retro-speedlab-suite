import { onBeforeUnmount, onMounted } from 'vue'
import { postLive } from './liveApi'
import { loadedBundle } from './pageBundle'
import type { WatchdogState } from './watchdog'

const HEARTBEAT_MS = 30_000
const SECOND_MS = 1000
const BYTES_PER_MB = 1024 * 1024

export type Video = Pick<HTMLVideoElement, 'readyState' | 'paused' | 'getVideoPlaybackQuality'>

export interface Page {
  id: string
  build: string | null
  scene: string
  uptimeMs: number
  heapBytes: number | null
}

interface HeapPerformance extends Performance {
  memory: { usedJSHeapSize: number }
}

const heapBytes = () => ('memory' in performance ? (performance as HeapPerformance).memory.usedJSHeapSize : null)

const seconds = (milliseconds: number) => milliseconds / SECOND_MS

export const onAirVideo = (scene: string, replay: Video | null, screen: Video) =>
  scene === 'intermission' && replay !== null ? replay : screen

export const heartbeat = (page: Page, watch: WatchdogState, video: Video) => {
  const quality = video.getVideoPlaybackQuality()
  return {
    page: page.id,
    build: page.build,
    on_air: watch.onAir,
    scene: page.scene,
    uptime_seconds: seconds(page.uptimeMs),
    frame_age_seconds: seconds(watch.pictureAgeMs),
    data_age_seconds: seconds(watch.dataAgeMs),
    reloads: watch.reloads.count,
    reloaded_at: watch.reloads.at === null ? null : new Date(watch.reloads.at).toISOString(),
    reload_reason: watch.reloads.reason,
    heap_mb: page.heapBytes === null ? null : page.heapBytes / BYTES_PER_MB,
    video: {
      ready_state: video.readyState,
      paused: video.paused,
      dropped_frames: quality.droppedVideoFrames,
      total_frames: quality.totalVideoFrames,
      stalled: watch.media.stalled,
      waiting: watch.media.waiting,
      errors: watch.media.error,
    },
  }
}

export const useHeartbeat = (watch: () => WatchdogState, scene: () => string, video: () => Video) => {
  const id = crypto.randomUUID()
  const build = loadedBundle()
  const opened = Date.now()
  let timer: number | undefined
  const send = () => {
    const page = { id, build, scene: scene(), uptimeMs: Date.now() - opened, heapBytes: heapBytes() }
    postLive('heartbeat', heartbeat(page, watch(), video())).catch((error) => console.error(error))
  }
  onMounted(() => {
    timer = window.setInterval(send, HEARTBEAT_MS)
  })
  onBeforeUnmount(() => window.clearInterval(timer))
}
