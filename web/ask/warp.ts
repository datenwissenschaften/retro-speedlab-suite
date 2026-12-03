export type Direction = 'in' | 'out'

export interface WarpFrame {
  scale: number
  frequency: number
  opacity: number
}

export interface WarpTarget {
  sheet: HTMLElement
  noise: SVGFETurbulenceElement
  shift: SVGFEDisplacementMapElement
}

export const WARP_MS = 900
// The displacement in pixels at the strongest tear, and the noise's grain from coarse waves to fine static.
const MAX_SCALE = 160
const CALM_FREQUENCY = 0.004
const TORN_FREQUENCY = 0.04
// A new noise pattern every few frames makes the tear flicker like a bad signal.
const SEEDS = 9
const FRAMES_PER_SEED = 3
// The tear, with the magenta and mint fringes of a signal splitting.
const FILTER =
  'url(#oracle-warp) drop-shadow(4px 0 0 rgb(255 79 216 / 0.55)) drop-shadow(-4px 0 0 rgb(97 231 207 / 0.55))'

const clamped = (progress: number): number => Math.min(Math.max(progress, 0), 1)

// How torn the cabinet is: everything when it starts coming in, nothing once it has settled.
export function warpAt(progress: number, direction: Direction, reduced: boolean): WarpFrame {
  const step = clamped(progress)
  const left = direction === 'in' ? 1 - step : step
  const torn = left * left
  return {
    scale: reduced ? 0 : MAX_SCALE * torn,
    frequency: CALM_FREQUENCY + (TORN_FREQUENCY - CALM_FREQUENCY) * torn,
    opacity: 1 - left * left * left,
  }
}

function paint(target: WarpTarget, frame: WarpFrame, count: number): void {
  target.shift.setAttribute('scale', frame.scale.toFixed(1))
  target.noise.setAttribute('baseFrequency', `${frame.frequency.toFixed(4)} ${(frame.frequency * 3).toFixed(4)}`)
  target.noise.setAttribute('seed', String(Math.floor(count / FRAMES_PER_SEED) % SEEDS))
  target.sheet.style.opacity = frame.opacity.toFixed(3)
}

export function warp(target: WarpTarget, direction: Direction, reduced: boolean): Promise<void> {
  target.sheet.style.filter = reduced ? '' : FILTER
  return new Promise((done) => {
    const start = performance.now()
    let count = 0
    const tick = (now: number): void => {
      const progress = (now - start) / WARP_MS
      paint(target, warpAt(progress, direction, reduced), count++)
      if (progress < 1) {
        requestAnimationFrame(tick)
        return
      }
      // A still filter would keep blurring the text and costing frames.
      target.sheet.style.filter = ''
      done()
    }
    requestAnimationFrame(tick)
  })
}
