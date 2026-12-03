import { onBeforeUnmount, onMounted, ref } from 'vue'
import { fetchGames, type GameEntry } from './intermission'

const GAMES_REFRESH_MS = 600_000

export const beatenLine = (collection: string, games: readonly GameEntry[]) =>
  games.length === 0
    ? null
    : `${collection} · ${games.filter((game) => game.run?.won).length} of ${games.length} beaten`

export const useGames = () => {
  const games = ref<GameEntry[]>([])
  let timer: number | undefined
  const load = async () => {
    try {
      games.value = await fetchGames()
    } catch (error) {
      console.error('The collection is unavailable', error)
      games.value = []
    }
  }
  onMounted(() => {
    load()
    timer = window.setInterval(load, GAMES_REFRESH_MS)
  })
  onBeforeUnmount(() => window.clearInterval(timer))
  return games
}
