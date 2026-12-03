import assert from 'node:assert/strict'
import { test, vi } from 'vitest'
import { faster, fetchVersion, following, playlist, stateAt, upcoming, videoOf } from './movie'

const MOVIE = {
  version: 'abc123def456',
  frames: 300,
  seconds: 5,
  frame_rate: 60,
  part: 'Level 1',
  segments: [
    { state: 'Menu', start_frame: 0, frames: 120 },
    { state: 'Play', start_frame: 120, frames: 180 },
  ],
}

const keepKey = () => {
  globalThis.window = { sessionStorage: { getItem: () => 'secret' } } as unknown as Window & typeof globalThis
}

test('the movie is fetched by its version with the stream key in a header', async () => {
  keepKey()
  const sent: [string, RequestCache, string | null][] = []
  vi.stubGlobal('fetch', async (request: Request) => {
    sent.push([request.url, request.cache, request.headers.get('x-api-key')])
    return new Response('{}', { headers: { etag: `"${MOVIE.version}"` } })
  })
  await fetchVersion('movie.mp4', MOVIE.version, 'blob')
  vi.unstubAllGlobals()
  assert.deepEqual(sent, [['https://api.retrospeedlab.com/live/movie.mp4?v=abc123def456', 'no-cache', 'secret']])
})

test('the playhead names the state its segment plays in', () => {
  assert.equal(stateAt(MOVIE, 0), 'Menu')
  assert.equal(stateAt(MOVIE, 1.99), 'Menu')
  assert.equal(stateAt(MOVIE, 2), 'Play')
  assert.equal(stateAt(MOVIE, 5), 'Play')
})

test('a new route is faster when it takes less time from power-on', () => {
  assert.equal(faster({ ...MOVIE, seconds: 4 }, MOVIE), true)
  assert.equal(faster({ ...MOVIE, seconds: 6 }, MOVIE), false)
  assert.equal(faster({ ...MOVIE, seconds: 4, part: 'Level 2' }, MOVIE), false)
})

test('a gzipped file of the movie version counts despite its weak ETag', async () => {
  keepKey()
  const served = (etag: string) => async () => new Response('{}', { headers: { etag } })
  vi.stubGlobal('fetch', served(`W/"${MOVIE.version}"`))
  assert.deepEqual((await fetchVersion('movie-ram.json', MOVIE.version, 'json')).data, {})
  vi.stubGlobal('fetch', served('W/"older"'))
  await assert.rejects(fetchVersion('movie-ram.json', MOVIE.version, 'json'), /has no movie-ram.json abc123def456/)
  vi.unstubAllGlobals()
})

test('the run loops through the best video of every level, then the full run once there is one', () => {
  const level = (part: string, version: string) => ({ ...MOVIE, part, version, video: `levels/${part.at(-1)}.mp4` })
  const reel = [level('Level 1', 'a'), level('Level 2', 'b')]
  const run = { movie: { ...MOVIE, version: 'm' }, reel } as never
  const full = { movie: { ...MOVIE, version: 'f', part: 'Full run' }, reel } as never

  assert.deepEqual(
    playlist(run).map((movie) => movie.version),
    ['a', 'b'],
  )
  assert.deepEqual(
    playlist(full).map((movie) => movie.version),
    ['a', 'b', 'f'],
  )
  assert.deepEqual(playlist({ movie: MOVIE, reel: [] } as never), [MOVIE])
  assert.deepEqual(playlist(null), [])
  assert.equal(following(reel, reel[0]).version, 'b')
  assert.equal(following(reel, reel[1]).version, 'a')
  assert.equal(videoOf(reel[1]), 'levels/2.mp4')
  assert.equal(videoOf(MOVIE), 'movie.mp4')
})

test('a new video of the only level is lined up while its old video still plays', () => {
  const old = { ...MOVIE, part: 'Stage 1', version: 'old' }
  const clean = { ...MOVIE, part: 'Stage 1', version: 'clean' }

  assert.equal(upcoming([clean], old)?.version, 'clean')
  assert.equal(upcoming([clean], null)?.version, 'clean')
  assert.equal(upcoming([], null), null)
})
