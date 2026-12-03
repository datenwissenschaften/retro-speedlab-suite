import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'
import type { Questions } from './types'

const SHOW_MS = 20000

const questionKey = (item: { at: string; viewer: string }) => `${item.at}:${item.viewer}`

export const useAskedQuestion = (questions: Ref<Questions | null>) => {
  const shownKey = ref<string | null>(null)
  let seen: string | null | undefined
  let timer: number | undefined
  const latest = computed(() => questions.value?.items.at(-1) ?? null)

  watch(latest, (item) => {
    const key = item ? questionKey(item) : null
    if (seen !== undefined && key !== null && key !== seen) {
      window.clearTimeout(timer)
      shownKey.value = key
      timer = window.setTimeout(() => {
        shownKey.value = null
      }, SHOW_MS)
    }
    seen = key
  })
  onBeforeUnmount(() => window.clearTimeout(timer))

  return computed(() => (latest.value && questionKey(latest.value) === shownKey.value ? latest.value : null))
}
