import { counted, words } from './naming'
import type { LevelPractice, Speedrun, Split } from './types'

const levelSplits = (run: Speedrun) =>
  run.splits.filter((split) => run.levels.some((level) => level.name === split.level))

export const levelsBeaten = (run: Speedrun) =>
  `${run.won ? run.levels.length : levelSplits(run).length} of ${run.levels.length}`

export const searchedState = (run: Speedrun) => run.search?.state ?? run.searching

export const levelOf = (run: Speedrun, state: string) => run.levels.find((level) => level.states.includes(state))?.name

const firstState = (run: Speedrun, name: string) => run.levels.find((level) => level.name === name)?.states[0] ?? name

const progressText = (practice: LevelPractice | undefined, first: string) => {
  if (!practice) return null
  if (practice.beaten) return 'beaten'
  const reached = practice.reached === first ? [] : [words(practice.reached)]
  const details = Object.entries(practice.details).map(([name, value]) => `${name} ${value}`)
  return [...(practice.loaded ? ['practising'] : []), ...reached, counted(practice.pieces, 'piece'), ...details].join(
    ' · ',
  )
}

const goalDistance = (run: Speedrun, name: string) => {
  const states = run.levels.find((level) => level.name === name)?.states ?? []
  const known = states.flatMap((candidate) => {
    const distance = run.closest?.[candidate]
    return distance === undefined ? [] : [distance]
  })
  return known.length ? Math.min(...known) : null
}

const savedSeconds = (split: Split | undefined, frameRate: number) => {
  if (!split?.first_seconds) return null
  const frames = Math.round((split.first_seconds - split.level_seconds) * frameRate)
  return frames > 0 ? frames / frameRate : null
}

const withGoal = (progress: string | null, distance: number | null) =>
  distance === null ? progress : [progress, `${counted(distance, 'frame')} before the goal`].filter(Boolean).join(' · ')

export const levelRows = (run: Speedrun, state: string | null) => {
  const current = state === null ? null : (levelOf(run, state) ?? state)
  const names = [...(run.opening ? [run.opening] : []), ...run.levels.map(({ name }) => name)]
  return names.map((name) => {
    const split = run.splits.find((candidate) => candidate.level === name)
    const practice = run.practice?.[name]
    return {
      level: name === run.opening ? words(name) : name,
      time: split?.level_seconds ?? null,
      saved: savedSeconds(split, run.frame_rate),
      practice: practice?.beaten && practice.loaded ? practice.seconds : null,
      progress: practice?.beaten
        ? progressText(practice, firstState(run, name))
        : withGoal(progressText(practice, firstState(run, name)), goalDistance(run, name)),
      beaten: practice?.beaten ?? false,
      split: run.won ? (split?.seconds ?? null) : null,
      current: name === current,
    }
  })
}
