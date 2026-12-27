import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { getJson } from './liveApi'
import { ENGAGEMENT_REFRESH_MS, ENGAGEMENT_TIMEOUT_MS } from './ranking'

export type Variants = Readonly<Record<string, string>>

export interface StreamVariants {
  variants: Variants
  shipped: Variants
  until: number | null
}

const MIN_REFETCH_MS = 10_000

const isVariants = (value: unknown): value is Variants =>
  typeof value === 'object' &&
  value !== null &&
  !Array.isArray(value) &&
  Object.values(value).every((variant) => typeof variant === 'string')

export const parseStreamVariants = (body: unknown): StreamVariants => {
  if (typeof body !== 'object' || body === null || !('variants' in body) || !('shipped' in body) || !('until' in body))
    throw new Error('Stream variants need variants, shipped winners and an until')
  const { variants, shipped, until } = body
  const untilMs = typeof until === 'string' ? Date.parse(until) : Number.NaN
  if (!isVariants(variants) || !isVariants(shipped) || Number.isNaN(untilMs))
    throw new Error(`The stream variants answer has an unknown shape: ${JSON.stringify(body)}`)
  return { variants, shipped, until: untilMs }
}

export const shownVariants = (answer: StreamVariants): Variants => ({ ...answer.shipped, ...answer.variants })

export const refetchDelay = (until: number | null, now: number) =>
  until === null ? ENGAGEMENT_REFRESH_MS : Math.min(ENGAGEMENT_REFRESH_MS, Math.max(MIN_REFETCH_MS, until - now))

export const emphasizesHighscore = (variants: Variants) => variants.overlay_emphasis === 'highscore'

export const showsStory = (variants: Variants) => variants.story_intro === 'on'

const fetchStreamVariants = async (): Promise<StreamVariants> => {
  try {
    return parseStreamVariants(await getJson<unknown>('/engagement/variants/stream', ENGAGEMENT_TIMEOUT_MS))
  } catch (error) {
    console.info('The stream variants are unavailable, the overlay keeps its current layout', error)
    return { variants: {}, shipped: {}, until: null }
  }
}

// exposures report only the tested variants, so a shipped winner's blocks never count as a test's
export const useStreamVariants = () => {
  const answer = ref<StreamVariants>({ variants: {}, shipped: {}, until: null })
  let timer: number | undefined
  const load = async () => {
    answer.value = await fetchStreamVariants()
    timer = window.setTimeout(load, refetchDelay(answer.value.until, Date.now()))
  }
  onMounted(load)
  onBeforeUnmount(() => window.clearTimeout(timer))
  return { tested: computed(() => answer.value.variants), shown: computed(() => shownVariants(answer.value)) }
}
