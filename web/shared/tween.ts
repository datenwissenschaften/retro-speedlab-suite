import { onBeforeUnmount, ref, watch } from 'vue'

const TWEEN_MS = 700

export const useTween = (source: () => number[] | null) => {
  const shown = ref<number[] | null>(source())
  let frame = 0
  watch(source, (goal) => {
    cancelAnimationFrame(frame)
    const from = shown.value
    if (goal === null || from === null || from.length !== goal.length) {
      shown.value = goal
      return
    }
    let start: number | null = null
    const step = (time: number) => {
      start ??= time
      const progress = Math.min(1, (time - start) / TWEEN_MS)
      const eased = 1 - (1 - progress) ** 3
      shown.value = goal.map((value, index) => from[index] + (value - from[index]) * eased)
      if (progress < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
  })
  onBeforeUnmount(() => cancelAnimationFrame(frame))
  return shown
}
