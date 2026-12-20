import assert from 'node:assert/strict'
import { test, vi } from 'vitest'
import { nextTick, ref } from 'vue'
import { exposureOf, useExposures, type Exposure, type Showing } from './exposure'
import { postWithKey } from './liveApi'
import type { Variants } from './streamVariants'

vi.mock('./liveApi', () => ({ postWithKey: vi.fn(() => Promise.resolve()) }))

const STARTED = Date.parse('2026-11-16T10:00:00Z')
const showing: Showing = {
  item: 'run',
  game: 'comet_courier',
  arm: 'fixed',
  variants: { overlay_emphasis: 'balanced' },
  startedAt: STARTED,
}

test('an exposure names the surface, the item, the game, the arm, its time on screen and the variants', () => {
  assert.deepEqual(exposureOf('stream_scenes', showing, STARTED + 150_000), {
    surface: 'stream_scenes',
    item: 'run',
    game: 'comet_courier',
    arm: 'fixed',
    started_at: '2026-11-16T10:00:00.000Z',
    ended_at: '2026-11-16T10:02:30.000Z',
    variants: { overlay_emphasis: 'balanced' },
  })
  assert.equal(exposureOf('stream_clips', { ...showing, game: null }, STARTED + 1)?.game, null)
})

test('an exposure without time on screen is not sent', () => {
  assert.equal(exposureOf('stream_scenes', showing, STARTED), null)
})

test('a scene that runs into the next block ends its exposure when the variants switch', async () => {
  vi.useFakeTimers({ now: STARTED })
  const variants = ref<Variants>({ overlay_emphasis: 'balanced' })
  useExposures(
    'stream_scenes',
    () => 'search',
    () => 'comet_courier',
    () => ({ arm: 'fixed', variants: variants.value }),
  )
  vi.setSystemTime(STARTED + 60_000)
  variants.value = { overlay_emphasis: 'balanced' }
  await nextTick()
  assert.equal(vi.mocked(postWithKey).mock.calls.length, 0)
  vi.setSystemTime(STARTED + 120_000)
  variants.value = { overlay_emphasis: 'highscore' }
  await nextTick()
  const [[url, sent]] = vi.mocked(postWithKey).mock.calls
  assert.equal(url, '/engagement/exposures')
  assert.deepEqual((sent as Exposure).variants, { overlay_emphasis: 'balanced' })
  assert.equal((sent as Exposure).ended_at, '2026-11-16T10:02:00.000Z')
  vi.useRealTimers()
})
