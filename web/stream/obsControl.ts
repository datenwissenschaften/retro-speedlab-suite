export const CHECK_INTERVAL_MS = 10_000
// Twitch's disconnect protection bridges a gap of up to 90 s, so a shorter pause would keep the old broadcast
export const RESTART_PAUSE_MS = 120_000
const FULL_CONTROL_LEVEL = 5
const DAY_MS = 86_400_000

export interface ObsStudio {
  getControlLevel: (callback: (level: number) => void) => void
  getStatus: (callback: (status: { streaming: boolean }) => void) => void
  startStreaming: () => void
  stopStreaming: () => void
}

export interface ObsReport {
  level: number
  action: 'blocked' | 'watching' | 'stopped' | 'started'
}

declare global {
  interface Window {
    obsstudio?: ObsStudio
  }
}

const utcDay = (milliseconds: number) => Math.floor(milliseconds / DAY_MS)

export const createObsControl = (studio: ObsStudio, report: (report: ObsReport) => void) => {
  let day = utcDay(Date.now())
  let pausedUntil = 0
  let timer: ReturnType<typeof setInterval> | undefined

  const keepStreaming = (level: number) => {
    const now = Date.now()
    const restart = utcDay(now) > day
    day = utcDay(now)
    studio.getStatus(({ streaming }) => {
      if (streaming && restart) {
        studio.stopStreaming()
        pausedUntil = now + RESTART_PAUSE_MS
        report({ level, action: 'stopped' })
      } else if (!streaming && now >= pausedUntil) {
        studio.startStreaming()
        report({ level, action: 'started' })
      }
    })
  }
  const watch = (level: number) => {
    if (level < FULL_CONTROL_LEVEL) {
      report({ level, action: 'blocked' })
      return
    }
    report({ level, action: 'watching' })
    timer = setInterval(() => keepStreaming(level), CHECK_INTERVAL_MS)
  }

  return {
    start() {
      studio.getControlLevel(watch)
    },
    stop() {
      clearInterval(timer)
    },
  }
}
