import assert from 'node:assert/strict'
import { test } from 'vitest'
import { exposureOf, type Showing } from './exposure'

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
