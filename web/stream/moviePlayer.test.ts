import assert from 'node:assert/strict'
import { afterEach, test, vi } from 'vitest'
import { MINIMUM_LOOP_MS, createMoviePlayer, holdMs } from './moviePlayer'

const movie = (version, seconds) => ({
  version,
  frames: seconds * 60,
  seconds,
  frame_rate: 60,
  part: 'Level 1',
  segments: [{ state: 'Menu', start_frame: 0, frames: seconds * 60 }],
})
const FIRST = movie('a', 10)
const FASTER = movie('b', 9)
const MENU = movie('m', 1)

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const settle = async () => {
  for (let round = 0; round < 10; round += 1)
    await new Promise((resolve) => {
      setTimeout(resolve, 0)
    })
}

const fakeVideo = () => {
  const listeners = {}
  return {
    frameCallbacks: [],
    plays: 0,
    src: null,
    currentTime: 3,
    addEventListener: (name, listener) => {
      listeners[name] = listener
    },
    removeEventListener: (name) => {
      delete listeners[name]
    },
    removeAttribute() {
      this.src = null
    },
    pause: () => {},
    play() {
      this.plays += 1
      return Promise.resolve()
    },
    requestVideoFrameCallback(callback) {
      return this.frameCallbacks.push(callback)
    },
    cancelVideoFrameCallback: () => {},
    frame(mediaTime) {
      this.frameCallbacks.at(-1)(0, { mediaTime })
    },
    end: () => listeners.ended(),
  }
}

const VIDEO_TYPE = 'video/'

const installBrowser = (served) => {
  const requested = []
  const revoked = []
  globalThis.window = {
    sessionStorage: { getItem: () => 'secret' },
    setTimeout: (callback, milliseconds) => setTimeout(callback, milliseconds),
    clearTimeout: (timer) => clearTimeout(timer),
  }
  globalThis.URL.createObjectURL = (blob) => `blob:${blob.type.replace(VIDEO_TYPE, '')}`
  globalThis.URL.revokeObjectURL = (source) => revoked.push(source)
  vi.stubGlobal('fetch', async (request) => {
    requested.push(request.url)
    const version = new URL(request.url).searchParams.get('v')
    return new Response('', { headers: { etag: `"${served(version)}"`, 'content-type': `${VIDEO_TYPE}${version}` } })
  })
  return { requested, revoked }
}

const player = (video) => {
  const shown = []
  const loaded = []
  const times = []
  const ends = []
  const instance = createMoviePlayer({
    video: () => video,
    onMovie: (current, newRoute) => shown.push([current.version, newRoute]),
    onLoaded: (current, source) => loaded.push([current.version, source]),
    onTime: (seconds) => times.push(seconds),
    onEnded: () => ends.push(true),
  })
  instance.start()
  return { instance, shown, loaded, times, ends }
}

test('a loaded movie waits for its turn, then plays from power-on and reports the playhead and its end', async () => {
  const { requested } = installBrowser((version) => version)
  const video = fakeVideo()
  const { instance, shown, loaded, times, ends } = player(video)

  instance.show(null)
  instance.show(FIRST)
  instance.show(FIRST)
  await settle()
  assert.equal(video.src, null)
  instance.replay()
  video.frame(1.5)
  video.end()
  await settle()
  instance.pause()
  instance.replay()

  assert.deepEqual(requested, ['https://api.retrospeedlab.com/live/movie.mp4?v=a'])
  assert.deepEqual(loaded, [['a', 'blob:a']])
  assert.equal(video.src, 'blob:a')
  assert.deepEqual(shown, [['a', false]])
  assert.deepEqual(times, [1.5])
  assert.equal(ends.length, 1)
  assert.equal(video.plays, 2)
  assert.equal(video.currentTime, 0)
})

test('a newer movie waits for the next turn and announces a faster route', async () => {
  const { revoked } = installBrowser((version) => version)
  const video = fakeVideo()
  const { instance, shown } = player(video)

  instance.show(FIRST)
  await settle()
  instance.replay()
  instance.show(FASTER)
  await settle()
  assert.equal(video.src, 'blob:a')
  instance.replay()

  assert.equal(video.src, 'blob:b')
  assert.deepEqual(shown, [
    ['a', false],
    ['b', true],
  ])
  assert.deepEqual(revoked, ['blob:a'])
})

test('a movie the backend does not hold yet is not played', async () => {
  installBrowser(() => 'older')
  const video = fakeVideo()
  const { instance, shown, loaded } = player(video)

  instance.show(FIRST)
  await settle()
  instance.replay()
  instance.stop()

  assert.deepEqual([shown, loaded], [[], []])
  assert.equal(video.src, null)
})

test('a clip shorter than the minimum loop holds its last frame until the loop has lasted the minimum', async () => {
  installBrowser((version) => version)
  const video = fakeVideo()
  const { instance, ends } = player(video)

  instance.show(MENU)
  await settle()
  vi.useFakeTimers()
  instance.replay()
  video.end()
  vi.advanceTimersByTime(MINIMUM_LOOP_MS - MENU.seconds * 1000 - 1)
  assert.equal(ends.length, 0)
  vi.advanceTimersByTime(1)

  assert.equal(ends.length, 1)
  assert.equal(video.src, 'blob:m')
  assert.equal(video.plays, 1)
})

test('a replay or a pause during the hold cancels it', async () => {
  installBrowser((version) => version)
  const video = fakeVideo()
  const { instance, ends } = player(video)

  instance.show(MENU)
  await settle()
  vi.useFakeTimers()
  instance.replay()
  video.end()
  instance.replay()
  video.end()
  instance.pause()
  vi.advanceTimersByTime(MINIMUM_LOOP_MS)

  assert.equal(ends.length, 0)
  assert.equal(video.plays, 2)
})

test('only clips shorter than the minimum loop hold, and only for the rest of the minimum', () => {
  assert.equal(holdMs(MENU), MINIMUM_LOOP_MS - 1000)
  assert.equal(holdMs(movie('long', MINIMUM_LOOP_MS / 1000)), 0)
  assert.equal(holdMs(FIRST), 0)
})
