import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { API_BASE_URL } from '@shared/api'
import { getJson, REQUEST_TIMEOUT_MS } from './liveApi'
import { rankedOrder, type Ranking } from '@shared/ranking'
import type { GameSpeedrun, Speedrun } from '@shared/types'

export const INTERMISSION_AFTER_MS = 30_000
const REPLAY_REFRESH_MS = 60_000
const GAME_STORAGE = 'stream-live-game'

export interface RunSummary {
  updated_at: string
  won: boolean
  seconds: number
  levels_cleared: number
  levels: number
}

export interface GameEntry {
  slug: string
  title: string
  version: string
  pitch: string
  released: string
  live: boolean
  run: RunSummary | null
}

export interface Replay {
  game: string
  run: GameSpeedrun
}

export type ReplayKind = 'run' | 'movie'

export interface ReplayVideo {
  kind: ReplayKind
  source: string
}

export const silent = (heardAt: number, now: number) => now - heardAt >= INTERMISSION_AFTER_MS

export const lastSearchedGame = (games: GameEntry[]) => {
  const live = games.find((game) => game.live)
  if (live) return live.slug
  const reported = games.flatMap((game) => (game.run ? [{ slug: game.slug, at: game.run.updated_at }] : []))
  const latest = reported.reduce<(typeof reported)[number] | null>(
    (best, game) => (best === null || game.at > best.at ? game : best),
    null,
  )
  return latest === null ? null : latest.slug
}

const gamePath = (game: string, path: string) => `/games/${encodeURIComponent(game)}/${path}`

export const replayVideo = (replay: Replay): ReplayVideo | null => {
  if (replay.run.run_video !== null)
    return { kind: 'run', source: `${API_BASE_URL}${gamePath(replay.game, 'run.mp4')}?v=${replay.run.run_video}` }
  if (replay.run.movie_video !== null)
    return { kind: 'movie', source: `${API_BASE_URL}${gamePath(replay.game, 'movie.mp4')}?v=${replay.run.movie_video}` }
  return null
}

export const storyVideo = (replay: Replay) =>
  replay.run.story_video === null
    ? null
    : `${API_BASE_URL}${gamePath(replay.game, 'story.mp4')}?v=${replay.run.story_video}`

export const onScreen = (video: ReplayVideo, story: string | null, telling: boolean) =>
  telling && story !== null ? story : video.source

export const restartReplay = (video: Pick<HTMLVideoElement, 'load' | 'play'>) => {
  video.load()
  return video.play()
}

export const releaseReplay = (video: Pick<HTMLVideoElement, 'pause' | 'removeAttribute' | 'load'>) => {
  video.pause()
  video.removeAttribute('src')
  video.load()
}

const searchState = (paused: boolean) => `The AI's search is ${paused ? 'paused' : 'restarting'}`

export const intermissionLine = (title: string | null, kind: ReplayKind | null, paused: boolean) => {
  const game = title === null ? '' : ` of ${title}`
  if (kind === 'run') return `${searchState(paused)}, replaying its fastest full run${game} so far`
  if (kind === 'movie') return `${searchState(paused)}, replaying its best attempt${game} so far`
  return searchState(paused)
}

export const intermissionCopy = (paused: boolean) =>
  paused
    ? `${searchState(paused)}. The live search returns here by itself once it resumes.`
    : `${searchState(paused)}. The stream switches back to the live search by itself as soon as it reports again.`

export const storyLine = (title: string | null) =>
  title === null ? 'First the story, then my run' : `First the story, then my run of ${title}`

export const bestRunsLine = (title: string | null, kind: ReplayKind | null) => {
  const game = title === null ? '' : ` of ${title}`
  if (kind === 'run') return `Replays of verified records: the fastest full run${game}`
  if (kind === 'movie') return `Replays of verified records: the best attempt${game}`
  return 'Replays of verified records'
}

const replayable = (games: readonly GameEntry[]) => games.flatMap((entry) => (entry.run !== null ? [entry.slug] : []))

export const bestRunsReel = (ranking: Ranking, games: readonly GameEntry[]) => rankedOrder(ranking, replayable(games))

export const clipOrder = (ranking: Ranking, shown: string, games: readonly GameEntry[]) => {
  const reel = replayable(games)
  if (!reel.includes(shown)) return rankedOrder(ranking, reel)
  return ranking.mode === 'fixed' ? [shown] : rankedOrder(ranking, [shown, ...reel.filter((slug) => slug !== shown)])
}

export const rotated = (reel: readonly string[], start: number) => [...reel.slice(start), ...reel.slice(0, start)]

export const fetchGames = () => getJson<GameEntry[]>('/games', REQUEST_TIMEOUT_MS)

const fetchGameSpeedrun = (game: string) => getJson<GameSpeedrun>(gamePath(game, 'speedrun'), REQUEST_TIMEOUT_MS)

const firstPlayable = async (reel: readonly string[]): Promise<Replay> => {
  const [game, ...rest] = reel
  const replay = { game, run: await fetchGameSpeedrun(game) }
  return replayVideo(replay) !== null || rest.length === 0 ? replay : firstPlayable(rest)
}

export const useIntermission = (
  speedrun: () => Speedrun | null,
  now: () => Date,
  ranking: () => Ranking,
  bestRuns: () => boolean,
  racing: () => string | null,
) => {
  const heardAt = ref(Date.now())
  const game = ref(window.sessionStorage.getItem(GAME_STORAGE))
  const replay = ref<Replay | null>(null)
  const reel = ref<string[]>([])
  const searchSilent = computed(() => silent(heardAt.value, now().getTime()))
  const active = computed(() => racing() !== null || bestRuns() || speedrun() === null || searchSilent.value)
  let turn = 0
  let timer: number | undefined

  const showReel = async () => {
    const race = racing()
    if (race !== null) return [race]
    if (bestRuns()) return bestRunsReel(ranking(), await fetchGames())
    const games = await fetchGames()
    const shown = game.value === null ? lastSearchedGame(games) : game.value
    return shown === null ? [] : clipOrder(ranking(), shown, games)
  }
  const load = async () => {
    const shownReel = await showReel()
    if (shownReel.length === 0) return
    reel.value = shownReel
    replay.value = await firstPlayable(rotated(reel.value, turn % reel.value.length))
    turn = reel.value.indexOf(replay.value.game)
  }
  const refresh = () => {
    if (active.value) load().catch((error) => console.error(error))
  }
  const advance = () => {
    turn += 1
    refresh()
  }

  watch(
    () => speedrun()?.updated_at,
    (reported) => {
      if (reported !== undefined) heardAt.value = Date.now()
    },
  )
  watch(
    () => speedrun()?.game?.id,
    (id) => {
      if (!id) return
      game.value = id
      window.sessionStorage.setItem(GAME_STORAGE, id)
    },
  )
  watch(active, (shown) => {
    if (!shown) turn = 0
  })
  watch([active, game, bestRuns, racing], refresh)
  onMounted(() => {
    timer = window.setInterval(refresh, REPLAY_REFRESH_MS)
  })
  onBeforeUnmount(() => window.clearInterval(timer))

  return {
    active,
    searchSilent,
    replay,
    video: computed(() => (replay.value ? replayVideo(replay.value) : null)),
    reel,
    loop: computed(() => reel.value.length <= 1),
    advance,
  }
}
