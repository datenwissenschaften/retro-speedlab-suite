import assert from 'node:assert/strict'
import { test } from 'vitest'
import { ENGAGEMENT_REFRESH_MS } from './ranking'
import { emphasizesHighscore, parseStreamVariants, refetchDelay, shownVariants, showsStory } from './streamVariants'

const UNTIL = '2026-11-16T20:30:00Z'

test('the stream variants are read with the shipped winners and the end of their time slice', () => {
  const body = { variants: { overlay_emphasis: 'highscore' }, shipped: { commentary_style: 'current' }, until: UNTIL }
  assert.deepEqual(parseStreamVariants(body), {
    variants: { overlay_emphasis: 'highscore' },
    shipped: { commentary_style: 'current' },
    until: Date.parse(UNTIL),
  })
  assert.throws(() => parseStreamVariants({ variants: { overlay_emphasis: 1 }, shipped: {}, until: UNTIL }))
  assert.throws(() => parseStreamVariants({ variants: {}, shipped: { title_style: 2 }, until: UNTIL }))
  assert.throws(() => parseStreamVariants({ variants: {}, until: UNTIL }))
  assert.throws(() => parseStreamVariants({ variants: {}, shipped: {}, until: 'later' }))
})

test('the overlay shows a shipped winner next to the tested variants', () => {
  const answer = { variants: { story_intro: 'on' }, shipped: { overlay_emphasis: 'highscore' }, until: null }
  assert.deepEqual(shownVariants(answer), { story_intro: 'on', overlay_emphasis: 'highscore' })
})

test('the variants are fetched again when their slice ends, at least every ten minutes', () => {
  const until = Date.parse(UNTIL)
  assert.equal(refetchDelay(until, until - 60_000), 60_000)
  assert.equal(refetchDelay(until, until - 3_600_000), ENGAGEMENT_REFRESH_MS)
  assert.equal(refetchDelay(until, until + 5000), 10_000)
  assert.equal(refetchDelay(null, until), ENGAGEMENT_REFRESH_MS)
})

test('only the highscore variant emphasizes the highscore, an absent experiment keeps the layout', () => {
  assert.equal(emphasizesHighscore({ overlay_emphasis: 'highscore' }), true)
  assert.equal(emphasizesHighscore({ overlay_emphasis: 'balanced' }), false)
  assert.equal(emphasizesHighscore({ title_style: 'challenge' }), false)
})

test('only the on variant of story_intro plays the story, an absent experiment goes straight to the run', () => {
  assert.equal(showsStory({ story_intro: 'on' }), true)
  assert.equal(showsStory({ story_intro: 'off' }), false)
  assert.equal(showsStory({ overlay_emphasis: 'highscore' }), false)
})
