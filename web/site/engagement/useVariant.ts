import { ref } from 'vue'
import { track } from '@/tracking/analytics'
import { loadVariants } from './api'
import { variantGoalEvent, variantViewEvent } from './events'
import type { Goal, VisitVariants } from './types'
import { controlOf, type Experiment, variantOf } from './variants'

let request: Promise<VisitVariants> | null = null

const visitVariants = () => {
  if (request === null) request = loadVariants()
  return request
}

const whenShown = (experiment: Experiment, send: (variant: string) => void) =>
  void visitVariants().then((answer) => {
    const variant = variantOf(answer.variants, experiment)
    if (variant !== null) send(variant)
  })

export const trackGoal = (experiment: Experiment, goal: Goal) =>
  whenShown(experiment, (variant) => track('variant-goal', variantGoalEvent(experiment, variant, goal)))

export const useVariant = <E extends Experiment>(experiment: E) => {
  const variant = ref(controlOf(experiment))
  let viewed = false

  whenShown(experiment, (shown) => {
    variant.value = shown
  })

  const view = () => {
    if (viewed) return
    viewed = true
    whenShown(experiment, (shown) => track('variant-view', variantViewEvent(experiment, shown)))
  }

  return { variant, view, goal: (goal: Goal) => trackGoal(experiment, goal) }
}
