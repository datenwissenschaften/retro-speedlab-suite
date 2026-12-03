import { compactNumber, wholeNumber } from './liveSearch'
import { plural } from '@shared/naming'
import type { SearchWorker } from '@shared/types'

const SHORT_ID_LENGTH = 4
const BASE36 = 36

export interface Attempts {
  source: string
  seeds: number[]
  width: number
  height: number
}

export const mosaicColumns = (tiles: number) => Math.ceil(Math.sqrt(tiles))

export const mosaicRows = (tiles: number) => Math.ceil(tiles / mosaicColumns(tiles))

const POLICY = 'policy'

const ROLE_NAMES: Record<string, string> = {
  scout: 'Scout',
  backtracker: 'Backtracker',
  'beam-scout': 'Beam Scout',
  'vision-scout': 'Vision Scout',
  polisher: 'Polisher',
  ppo: 'PPO Trainer',
}

export const roleOf = (worker: SearchWorker | undefined) => worker?.role ?? (worker?.mode === POLICY ? 'ppo' : null)

export const roleName = (role: string) => ROLE_NAMES[role] ?? role

export const emblemOf = (role: string) => `/images/roles/role-${role}.webp`

export const tileName = (seed: number, worker: SearchWorker | undefined, names: Map<number, string>) =>
  worker?.mode === POLICY ? 'PPO' : (names.get(seed) ?? shortId(seed))

export const workerNames = (workers: SearchWorker[], names: string[]) =>
  new Map(
    workers
      .filter((worker) => worker.mode !== POLICY)
      .slice(0, names.length)
      .map((worker, index) => [worker.seed, names[index]]),
  )

export const shortId = (seed: number) => `#${seed.toString(BASE36).slice(-SHORT_ID_LENGTH).toUpperCase()}`

export const bestSeed = (workers: SearchWorker[]) =>
  workers.reduce<SearchWorker | null>(
    (best, worker) =>
      worker.best_frames !== null && (best?.best_frames == null || worker.best_frames < best.best_frames)
        ? worker
        : best,
    null,
  )?.seed ?? null

export const tileLine = (worker: SearchWorker | undefined) => {
  if (!worker) return ''
  if (worker.mode === POLICY) return `${wholeNumber(worker.cells)} ${plural(worker.cells, 'episode')}`
  const found = worker.best_frames === null ? [] : [`${wholeNumber(worker.best_frames)} f`]
  return [
    ...(worker.mode ? [worker.mode] : []),
    `${compactNumber(worker.cells)} ${plural(worker.cells, 'cell')}`,
    ...found,
  ].join(' · ')
}
