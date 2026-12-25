import { computed, ref } from 'vue'
import { track } from '@/tracking/analytics'
import { loadRanking } from './api'
import { rankEvent, rankLink } from './events'
import { servedOrder, type Ranking } from '@shared/ranking'
import type { Surface } from './types'

export const useRanking = (surface: Surface) => {
  const ranking = ref<Ranking | null>(null)
  const request = loadRanking(surface)
  const viewed = new Set<string>()

  void request.then((answer) => {
    ranking.value = answer
  })

  const send = (event: 'rank-view' | 'rank-click', item: string) =>
    void request.then((answer) => track(event, rankEvent(surface, answer.mode, item)))

  const view = (item: string) => {
    if (viewed.has(item)) return
    viewed.add(item)
    send('rank-view', item)
  }

  return {
    served: computed(() => (ranking.value === null ? [] : servedOrder(ranking.value))),
    view,
    click: (item: string) => send('rank-click', item),
    // only a ranked visit tags its link, so every counted start has a view of the same arm
    link: (url: string) => (ranking.value === null ? url : rankLink(url, surface, ranking.value.mode)),
  }
}
