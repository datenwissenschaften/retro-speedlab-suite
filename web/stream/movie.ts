import type { ResponseType } from 'axios'
import { fetchLive } from './liveApi'
import { FULL_RUN } from './director'
import type { Movie, Speedrun } from '@shared/types'

export const stateAt = (movie: Movie, seconds: number) => {
  const frame = Math.floor(seconds * movie.frame_rate)
  const segment = movie.segments.findLast((candidate) => candidate.start_frame <= frame)
  if (!segment) throw new Error(`Movie ${movie.version} has no segment at ${seconds} s`)
  return segment.state
}

export const faster = (next: Movie, previous: Movie) => next.part === previous.part && next.seconds < previous.seconds

const MOVIE_VIDEO = 'movie.mp4'

export const videoOf = (movie: Movie) => movie.video ?? MOVIE_VIDEO

export const playlist = (run: Speedrun | null) => {
  const reel = run?.reel ?? []
  const movie = run?.movie ?? null
  const full = movie !== null && (movie.part === FULL_RUN || reel.length === 0)
  return [...reel, ...(full ? [movie] : [])]
}

export const following = (movies: Movie[], movie: Movie) => {
  const at = movies.findIndex((candidate) => candidate.version === movie.version)
  return movies[(at + 1) % movies.length] ?? null
}

export const upcoming = (movies: Movie[], playing: Movie | null) =>
  playing === null ? (movies[0] ?? null) : following(movies, playing)

export const fetchVersion = async <Data>(path: string, version: string, responseType: ResponseType) => {
  const response = await fetchLive<Data>(`${path}?v=${version}`, 'no-cache', responseType)
  const etag = response.headers.etag
  if (typeof etag !== 'string' || etag.replace(/^W\//, '') !== `"${version}"`)
    throw new Error(`The backend has no ${path} ${version}`)
  return response
}

export const downloadVideo = async (path: string, version: string) =>
  URL.createObjectURL((await fetchVersion<Blob>(path, version, 'blob')).data)
