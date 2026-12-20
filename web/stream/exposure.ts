import { watch } from 'vue'
import { postWithKey } from './liveApi'
import type { Arm } from '@shared/ranking'
import type { StreamSurface } from './ranking'
import type { Variants } from './streamVariants'

export interface Exposure {
  surface: StreamSurface
  item: string
  game: string | null
  arm: Arm
  started_at: string
  ended_at: string
  variants: Variants
}

export interface ExposureContext {
  arm: Arm
  variants: Variants
}

export interface Showing extends ExposureContext {
  item: string
  game: string | null
  startedAt: number
}

const iso = (milliseconds: number) => new Date(milliseconds).toISOString()

export const exposureOf = (surface: StreamSurface, showing: Showing, endedAt: number): Exposure | null =>
  endedAt > showing.startedAt
    ? {
        surface,
        item: showing.item,
        game: showing.game,
        arm: showing.arm,
        started_at: iso(showing.startedAt),
        ended_at: iso(endedAt),
        variants: showing.variants,
      }
    : null

let failureLogged = false

const report = (exposure: Exposure | null) => {
  if (exposure === null) return
  postWithKey('/engagement/exposures', exposure).catch((error) => {
    if (failureLogged) return
    failureLogged = true
    console.info('Exposures do not reach the backend', error)
  })
}

export const useExposures = (
  surface: StreamSurface,
  item: () => string | null,
  game: () => string | null,
  context: () => ExposureContext,
) => {
  let showing: Showing | null = null
  watch(
    // a scene running into the next switchback block starts a new exposure, so each block counts for its own variant
    [item, game, () => JSON.stringify(context().variants)],
    ([shownItem, shownGame, shownVariants]) => {
      if (showing !== null && showing.item === shownItem && JSON.stringify(showing.variants) === shownVariants) {
        showing = { ...showing, game: shownGame }
        return
      }
      if (showing !== null) report(exposureOf(surface, showing, Date.now()))
      showing = shownItem === null ? null : { ...context(), item: shownItem, game: shownGame, startedAt: Date.now() }
    },
    { immediate: true },
  )
}
