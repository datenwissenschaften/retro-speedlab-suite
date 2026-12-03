import assert from 'node:assert/strict'
import { test } from 'vitest'
import { heartbeat, onAirVideo, type Video } from './heartbeat'

const video: Video = {
  readyState: 4,
  paused: false,
  getVideoPlaybackQuality: () =>
    ({ droppedVideoFrames: 12, totalVideoFrames: 3600 }) as ReturnType<HTMLVideoElement['getVideoPlaybackQuality']>,
}

test('the heartbeat reports the picture and data age, the self-reloads and the video state', () => {
  const page = { id: 'page-1', build: '/assets/index-abc.js', scene: 'run', uptimeMs: 90_000, heapBytes: 52_428_800 }
  const watch = {
    onAir: true,
    pictureAgeMs: 1_500,
    dataAgeMs: 61_000,
    media: { stalled: 1, waiting: 2, error: 0 },
    reloads: { count: 1, at: Date.UTC(2026, 10, 17, 15, 0), reason: 'data' as const },
  }
  assert.deepEqual(heartbeat(page, watch, video), {
    page: 'page-1',
    build: '/assets/index-abc.js',
    on_air: true,
    scene: 'run',
    uptime_seconds: 90,
    frame_age_seconds: 1.5,
    data_age_seconds: 61,
    reloads: 1,
    reloaded_at: '2026-11-17T15:00:00.000Z',
    reload_reason: 'data',
    heap_mb: 50,
    video: { ready_state: 4, paused: false, dropped_frames: 12, total_frames: 3600, stalled: 1, waiting: 2, errors: 0 },
  })
})

test('a page that never reloaded reports no reload time', () => {
  const page = { id: 'page-2', build: null, scene: 'search', uptimeMs: 0, heapBytes: null }
  const watch = {
    onAir: false,
    pictureAgeMs: 0,
    dataAgeMs: 0,
    media: { stalled: 0, waiting: 0, error: 0 },
    reloads: { count: 0, at: null, reason: null },
  }
  const sent = heartbeat(page, watch, video)
  assert.equal(sent.reloaded_at, null)
  assert.equal(sent.heap_mb, null)
})

test('the heartbeat reports the replay video while the intermission is on air', () => {
  const replay: Video = { ...video, readyState: 1, paused: true }
  assert.equal(onAirVideo('intermission', replay, video), replay)
  assert.equal(onAirVideo('intermission', null, video), video)
  assert.equal(onAirVideo('run', replay, video), video)
})
