import type { Arm } from '@shared/ranking'
import type { Goal, Surface } from './types'

export const rankEvent = (surface: Surface, arm: Arm, item: string) => ({
  surface,
  item,
  arm,
  cell: `${surface}|${arm}|${item}`,
})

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
