import type { AxiosResponse } from 'axios'
import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'
import { fetchLive } from './liveApi'
import type { Attempts } from './mosaic'
import type { Search } from '@shared/types'

const REFRESH_MS = 1000

// A silent search keeps its last state in the snapshot, but its mosaic is gone, so asking for it only fails.
export const wantsAttempts = (search: Search | null, silent: boolean) => search !== null && !silent

const decoded = (source: string) =>
  new Promise<HTMLImageElement>((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = reject
    image.src = source
  })

const seedsOf = (response: AxiosResponse<Blob>) => {
  const seeds = response.headers['x-seeds']
  if (typeof seeds !== 'string') throw new Error('The attempts mosaic does not name its workers in X-Seeds')
  return seeds.split(',').map(Number)
}

export const useAttempts = (active: () => boolean): Ref<Attempts | null> => {
  const attempts = ref<Attempts | null>(null)
  let timer: number | undefined

  const show = (next: Attempts | null) => {
    if (attempts.value) URL.revokeObjectURL(attempts.value.source)
    attempts.value = next
  }

  const refresh = async () => {
    if (!active()) return show(null)
    try {
      const response = await fetchLive<Blob>('attempts.jpg', 'no-store', 'blob')
      const seeds = seedsOf(response)
      const source = URL.createObjectURL(response.data)
      const image = await decoded(source).catch((error) => {
        URL.revokeObjectURL(source)
        throw error
      })
      show({ source, seeds, width: image.naturalWidth, height: image.naturalHeight })
    } catch {
      show(null)
    }
  }

  onMounted(() => {
    timer = window.setInterval(refresh, REFRESH_MS)
  })
  onBeforeUnmount(() => {
    window.clearInterval(timer)
    show(null)
  })
  return attempts
}
