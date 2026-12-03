import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import { REQUEST_TIMEOUT_MS, requestConfig } from './liveApi'

const BUNDLE = /<script type="module"[^>]*\ssrc="([^"]+)"/
const BUNDLE_CHECK_MS = 60000
const RELEASE_SETTLE_MS = 15000
const SERVED_RETRY_MS = 5000

export const bundleOf = (html: string) => BUNDLE.exec(html)?.[1] ?? null

export const isNewBundle = (loaded: string | null, served: string | null) =>
  loaded !== null && served !== null && served !== loaded

export const loadedBundle = () => document.querySelector('script[type="module"][src]')?.getAttribute('src') ?? null

const servedBundle = async () => {
  try {
    const response = await axios.get<string>(
      window.location.href,
      requestConfig('no-store', 'text', REQUEST_TIMEOUT_MS),
    )
    return bundleOf(response.data)
  } catch (error) {
    console.error('The served page could not be read', error)
    return null
  }
}

const pause = (milliseconds: number) =>
  new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds)
  })

export const reloadWhenServed = async () => {
  while ((await servedBundle()) === null) await pause(SERVED_RETRY_MS)
  window.location.reload()
}

export const useDeployReload = (release: () => string | null, calm: () => boolean) => {
  const loaded = loadedBundle()
  const due = ref(false)
  let loadedRelease: string | null = null
  let checkTimer: number | undefined
  let settleTimer: number | undefined
  const checkBundle = async () => {
    if (isNewBundle(loaded, await servedBundle())) due.value = true
  }
  watch(release, (current) => {
    if (current === null) return
    if (loadedRelease === null) loadedRelease = current
    else if (current !== loadedRelease && settleTimer === undefined)
      settleTimer = window.setTimeout(() => {
        due.value = true
      }, RELEASE_SETTLE_MS)
  })
  watch(
    () => due.value && calm(),
    (ready) => {
      if (ready) reloadWhenServed()
    },
    { once: true },
  )
  onMounted(() => {
    checkTimer = window.setInterval(checkBundle, BUNDLE_CHECK_MS)
  })
  onBeforeUnmount(() => {
    window.clearInterval(checkTimer)
    window.clearTimeout(settleTimer)
  })
}
