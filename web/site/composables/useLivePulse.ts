import { onMounted, onUnmounted, ref } from 'vue'
import type { LivePulse } from '@/data/types'
import { speedlabApi } from '@/services/speedlab'

const POLL_MILLISECONDS = 30_000

export const useLivePulse = () => {
  const pulse = ref<LivePulse | null>(null)
  let timer: ReturnType<typeof setInterval> | null = null

  const load = async () => {
    try {
      pulse.value = await speedlabApi.getLivePulse()
    } catch (error) {
      console.error(error)
      pulse.value = null
    }
  }

  onMounted(() => {
    void load()
    timer = setInterval(load, POLL_MILLISECONDS)
  })
  onUnmounted(() => {
    if (timer !== null) clearInterval(timer)
  })

  return { pulse }
}
