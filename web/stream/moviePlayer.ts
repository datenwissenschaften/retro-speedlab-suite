import { downloadVideo, faster, videoOf } from './movie'
import type { Movie } from '@shared/types'

export interface MoviePlayerEvents {
  video: () => HTMLVideoElement
  onMovie: (movie: Movie, newRoute: boolean) => void
  onLoaded: (movie: Movie, source: string) => void
  onTime: (seconds: number) => void
  onEnded: () => void
}

export const MINIMUM_LOOP_MS = 8000
const SECOND_MS = 1000

export const holdMs = (movie: Movie) => Math.max(0, MINIMUM_LOOP_MS - movie.seconds * SECOND_MS)

interface Loaded {
  movie: Movie
  source: string
}

export const createMoviePlayer = (events: MoviePlayerEvents) => {
  let playing: Loaded | null = null
  let next: Loaded | null = null
  let loading: string | null = null
  let frameCallback = 0
  let hold: number | undefined

  const holdLastFrame = () => {
    if (playing) hold = window.setTimeout(events.onEnded, holdMs(playing.movie))
  }

  const showFrame = (_: number, metadata: VideoFrameCallbackMetadata) => {
    events.onTime(metadata.mediaTime)
    frameCallback = events.video().requestVideoFrameCallback(showFrame)
  }

  const play = (loaded: Loaded) => {
    const element = events.video()
    const newRoute = playing !== null && faster(loaded.movie, playing.movie)
    if (playing) URL.revokeObjectURL(playing.source)
    playing = loaded
    element.cancelVideoFrameCallback(frameCallback)
    element.src = loaded.source
    frameCallback = element.requestVideoFrameCallback(showFrame)
    events.onMovie(loaded.movie, newRoute)
  }

  const load = async (movie: Movie) => {
    loading = movie.version
    const source = await downloadVideo(videoOf(movie), movie.version).catch(() => null)
    if (loading !== movie.version) {
      if (source) URL.revokeObjectURL(source)
      return
    }
    loading = null
    if (!source) return
    if (next) URL.revokeObjectURL(next.source)
    next = { movie, source }
    events.onLoaded(movie, source)
  }

  const known = (movie: Movie) => [playing?.movie.version, next?.movie.version, loading].includes(movie.version)

  const replay = () => {
    window.clearTimeout(hold)
    if (next) {
      const coming = next
      next = null
      play(coming)
    }
    if (!playing) return
    const element = events.video()
    element.currentTime = 0
    element.play().catch((error) => console.error(error))
  }

  return {
    start() {
      events.video().addEventListener('ended', holdLastFrame)
    },
    show(movie: Movie | null) {
      if (movie && !known(movie)) load(movie)
    },
    replay,
    recover() {
      const element = events.video()
      if (element.error) element.load()
      element.cancelVideoFrameCallback(frameCallback)
      frameCallback = element.requestVideoFrameCallback(showFrame)
      replay()
    },
    pause() {
      window.clearTimeout(hold)
      events.video().pause()
    },
    stop() {
      const element = events.video()
      window.clearTimeout(hold)
      element.removeEventListener('ended', holdLastFrame)
      element.cancelVideoFrameCallback(frameCallback)
      element.pause()
      element.removeAttribute('src')
      for (const loaded of [playing, next]) if (loaded) URL.revokeObjectURL(loaded.source)
      playing = next = null
    },
  }
}
