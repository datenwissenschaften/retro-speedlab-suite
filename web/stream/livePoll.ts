import { onBeforeUnmount, onMounted, ref } from 'vue'
import { fetchLive } from './liveApi'

export const useLivePoll = <Data>(path: string, intervalMs: number) => {
  const data = ref<Data | null>(null)
  let timer: number | undefined
  const load = async () => {
    try {
      data.value = (await fetchLive<Data>(path, 'no-store', 'json')).data
    } catch {
      data.value = null
    }
  }
  onMounted(() => {
    load()
    timer = window.setInterval(load, intervalMs)
  })
  onBeforeUnmount(() => window.clearInterval(timer))
  return data
}
