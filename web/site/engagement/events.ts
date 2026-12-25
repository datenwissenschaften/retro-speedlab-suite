import type { Arm } from '@shared/ranking'
import type { Goal, Surface } from './types'

export const rankEvent = (surface: Surface, arm: Arm, item: string) => ({
  surface,
  item,
  arm,
  cell: `${surface}|${arm}|${item}`,
})

// a ranked link to the games site carries its surface's arm, so the games site counts the game started after it
export const rankLink = (url: string, surface: Surface, arm: Arm) => {
  const link = new URL(url)
  link.searchParams.set(surface, arm)
  return link.toString()
}

export const variantViewEvent = (experiment: string, variant: string) => ({
  experiment,
  variant,
  cell: `${experiment}|${variant}`,
})

export const variantGoalEvent = (experiment: string, variant: string, goal: Goal) => ({
  experiment,
  variant,
  goal,
  cell: `${experiment}|${variant}|${goal}`,
})
