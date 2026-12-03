import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'
import type { Blip } from './blips'
import { blips, revealTimes, revealedAt } from './typewriter'

const REDUCED_MOTION = '(prefers-reduced-motion: reduce)'

export function useTypewriter(text: Ref<string>, blip: Blip | null) {
  const shown = ref(0)
  let frame = 0

  const letters = computed(() => [...text.value])
  const typed = computed(() => letters.value.slice(0, shown.value).join(''))
  const typing = computed(() => shown.value < letters.value.length)

  const start = () => {
    window.cancelAnimationFrame(frame)
    if (window.matchMedia(REDUCED_MOTION).matches) {
      shown.value = letters.value.length
      return
    }
    const times = revealTimes(text.value)
    const sounding = blips(text.value)
    const began = performance.now()
    shown.value = 0
    const step = (now: number) => {
      const next = revealedAt(times, now - began)
      if (blip !== null && sounding.slice(shown.value, next).some(Boolean)) blip(letters.value[next - 1])
      shown.value = next
      if (next < times.length) frame = window.requestAnimationFrame(step)
    }
    frame = window.requestAnimationFrame(step)
  }

  watch(text, start, { immediate: true })
  onBeforeUnmount(() => window.cancelAnimationFrame(frame))

  return { typed, typing, shown }
}
