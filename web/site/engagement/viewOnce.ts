import type { Directive } from 'vue'

const HALF = 0.5
const STEPS = 100
const THRESHOLDS = Array.from({ length: STEPS + 1 }, (_, step) => step / STEPS)

const callbacks = new WeakMap<Element, () => void>()

const halfInView = (ratio: number, visibleHeight: number, viewportHeight: number) =>
  ratio >= HALF || visibleHeight >= viewportHeight * HALF

const seen = (entry: IntersectionObserverEntry) =>
  entry.isIntersecting && halfInView(entry.intersectionRatio, entry.intersectionRect.height, window.innerHeight)

let observer: IntersectionObserver | null = null

const forget = (element: Element) => {
  callbacks.delete(element)
  viewObserver().unobserve(element)
}

const fire = (element: Element) => {
  const callback = callbacks.get(element)
  forget(element)
  if (callback !== undefined) callback()
}

const viewObserver = (): IntersectionObserver => {
  if (observer === null) {
    observer = new IntersectionObserver((entries) => entries.filter(seen).forEach((entry) => fire(entry.target)), {
      threshold: THRESHOLDS,
    })
  }
  return observer
}

export const vViewOnce: Directive<Element, () => void> = {
  mounted: (element, binding) => {
    callbacks.set(element, binding.value)
    viewObserver().observe(element)
  },
  unmounted: forget,
}
