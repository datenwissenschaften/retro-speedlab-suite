import { reactive, ref } from 'vue'
import { track } from '@/tracking/analytics'
import { loadVariants } from './api'
import { variantGoalEvent, variantViewEvent } from './events'
import type { Goal, VisitVariants } from './types'
import { carriedLink, controlOf, type Experiment, type VariantOf, variantLink, variantOf } from './variants'

// the hero's text and a game page's opening link to no game of their own, so their goals ride along on the games links
const CARRIED: ReadonlySet<Experiment> = new Set(['hero_text', 'game_story'])
const carried = reactive(new Map<Experiment, string>())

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
  const served = ref<VariantOf<E> | null>(null)
  let viewed = false

  // a shipped winner shows to everyone but is no longer a test, so it sends no views, goals or tags
  void visitVariants().then((answer) => {
    const shipped = variantOf(answer.shipped, experiment)
    if (shipped !== null) variant.value = shipped
  })
  whenShown(experiment, (shown) => {
    variant.value = shown
    served.value = shown
  })

  // only a visit in the test tags its link, so every counted start has a view
  const link = (url: string) =>
    carriedLink(served.value === null ? url : variantLink(url, experiment, served.value), carried)

  const view = () => {
    if (viewed) return
    viewed = true
    whenShown(experiment, (shown) => {
      track('variant-view', variantViewEvent(experiment, shown))
      if (CARRIED.has(experiment)) carried.set(experiment, shown)
    })
  }

  return { variant, view, link, goal: (goal: Goal) => trackGoal(experiment, goal) }
}
