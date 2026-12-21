import { onBeforeUnmount, onMounted } from 'vue'
import { fetchLive } from './liveApi'
import { reloadWhenServed } from './pageBundle'

export const RECOVER_AFTER_MS = 30_000
export const RELOAD_AFTER_MS = 60_000
export const RELOAD_GAP_MS = 600_000
const CHECK_MS = 5_000
const RELOADS_STORAGE = 'stream-reloads'
const MEDIA_EVENTS = ['stalled', 'waiting', 'error'] as const

export type Remedy = 'none' | 'recover' | 'reload'
type ReloadReason = 'picture' | 'data'
type MediaEvent = (typeof MEDIA_EVENTS)[number]

export interface Reloads {
  count: number
  at: number | null
  reason: ReloadReason | null
}

export interface WatchdogState {
  onAir: boolean
  pictureAgeMs: number
  dataAgeMs: number
  media: Readonly<Record<MediaEvent, number>>
  reloads: Reloads
}

declare global {
  interface WindowEventMap {
    obsSourceActiveChanged: CustomEvent<{ active: boolean }>
  }
}

export const remedy = (staleMs: number, sinceRecoverMs: number | null, sinceReloadMs: number | null): Remedy => {
  if (staleMs >= RELOAD_AFTER_MS && (sinceReloadMs === null || sinceReloadMs >= RELOAD_GAP_MS)) return 'reload'
  if (staleMs >= RECOVER_AFTER_MS && (sinceRecoverMs === null || sinceRecoverMs >= RECOVER_AFTER_MS)) return 'recover'
  return 'none'
}

// The probe asks for the same snapshot, so a backend that answers it has already ended a data freeze.
export const reloadsAfterProbe = (pictureAgeMs: number, backendAnswers: boolean) =>
  backendAnswers && pictureAgeMs >= RELOAD_AFTER_MS

const readReloads = (): Reloads => {
  const stored = window.sessionStorage.getItem(RELOADS_STORAGE)
  return stored === null ? { count: 0, at: null, reason: null } : JSON.parse(stored)
}

const since = (at: number | null, now: number) => (at === null ? null : now - at)

const backendAnswers = () =>
  fetchLive('snapshot', 'no-store', 'json').then(
    () => true,
    () => false,
  )

export const useWatchdog = (moving: () => boolean, recover: () => void) => {
  const marks = { picture: Date.now(), data: Date.now() }
  const media: Record<MediaEvent, number> = { stalled: 0, waiting: 0, error: 0 }
  const listening = new AbortController()
  const playheads = new WeakMap<HTMLVideoElement, number>()
  let active = true
  let recoveredAt: number | null = null
  let reloading = false
  let timer: number | undefined

  const onAir = () => !document.hidden && active
  const markPicture = () => {
    marks.picture = Date.now()
  }
  const markData = () => {
    marks.data = Date.now()
  }
  const reload = async () => {
    reloading = true
    const answers = await backendAnswers()
    if (answers) markData()
    if (!reloadsAfterProbe(Date.now() - marks.picture, answers)) {
      reloading = false
      return
    }
    const reloads = { count: readReloads().count + 1, at: Date.now(), reason: 'picture' }
    window.sessionStorage.setItem(RELOADS_STORAGE, JSON.stringify(reloads))
    await reloadWhenServed()
  }
  const check = () => {
    const now = Date.now()
    if (!onAir() || !moving()) markPicture()
    if (!onAir()) markData()
    const picture = now - marks.picture
    const data = now - marks.data
    const action = remedy(Math.max(picture, data), since(recoveredAt, now), since(readReloads().at, now))
    if (action === 'recover') {
      recoveredAt = now
      recover()
    }
    if (action === 'reload' && !reloading) reload()
  }
  const listen = <Name extends keyof DocumentEventMap>(name: Name, handle: (event: DocumentEventMap[Name]) => void) =>
    document.addEventListener(name, handle, { capture: true, signal: listening.signal })

  onMounted(() => {
    listen('timeupdate', ({ target }) => {
      if (!(target instanceof HTMLVideoElement)) return
      const previous = playheads.get(target)
      if (previous === undefined || target.currentTime > previous) markPicture()
      playheads.set(target, target.currentTime)
    })
    for (const name of MEDIA_EVENTS)
      listen(name, (event) => {
        if (event.target instanceof HTMLVideoElement) media[name] += 1
      })
    window.addEventListener(
      'obsSourceActiveChanged',
      (event) => {
        active = event.detail.active
      },
      { signal: listening.signal },
    )
    timer = window.setInterval(check, CHECK_MS)
  })
  onBeforeUnmount(() => {
    listening.abort()
    window.clearInterval(timer)
  })

  return {
    markPicture,
    markData,
    state: (): WatchdogState => {
      const now = Date.now()
      return {
        onAir: onAir(),
        pictureAgeMs: now - marks.picture,
        dataAgeMs: now - marks.data,
        media: { ...media },
        reloads: readReloads(),
      }
    },
  }
}
