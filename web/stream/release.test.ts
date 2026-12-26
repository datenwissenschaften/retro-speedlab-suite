import assert from 'node:assert/strict'
import { test } from 'vitest'
import { headline, newGames, newestRelease, releaseBanner, releasedSince, type Release } from './release'

const game = (slug: string, released: string) => ({
  slug,
  title: slug,
  version: '2.0.0',
  pitch: '',
  released,
  live: false,
  run: null,
})

test('only the games released in the last fourteen days are new', () => {
  const games = [game('comet_courier', '2026-11-01'), game('caromfist', '2026-11-17')]
  assert.deepEqual(newGames(games, new Date('2026-11-20T12:00:00Z')), new Set(['caromfist']))
})

const release = (at: string, version: string, newGame: boolean): Release => ({
  slug: 'hushbeat',
  title: 'Hushbeat',
  version,
  pitch: 'A cat burglar who steps one tile per beat.',
  notes: ['Every heist gains a fourth room. The Strongroom ends Pawnshop Row.'],
  new_game: newGame,
  at,
})

test('a new game shows its pitch, a version bump its first note', () => {
  assert.deepEqual(releaseBanner(release('2026-11-17T10:00:00Z', '1.0.0', true)), {
    key: '2026-11-17T10:00:00Z',
    kicker: 'New game',
    title: 'Hushbeat',
    text: 'A cat burglar who steps one tile per beat.',
  })
  assert.equal(releaseBanner(release('2026-11-17T10:00:00Z', '2.0.0', false)).title, 'Hushbeat 2.0.0')
  assert.equal(releaseBanner(release('2026-11-17T10:00:00Z', '2.0.0', false)).text, 'Every heist gains a fourth room.')
})

test('a long headline is cut to fit the banner', () => {
  const text = headline(['word '.repeat(40)])
  assert.equal(text.length, 90)
  assert.ok(text.endsWith('…'))
})

test('only releases after the last look are shown, oldest first', () => {
  const releases = [release('2026-11-17T12:00:00Z', '2.1.0', false), release('2026-11-17T11:00:00Z', '2.0.0', false)]
  const fresh = releasedSince(releases, '2026-11-17T10:00:00Z').map((shown) => shown.version)
  assert.deepEqual(fresh, ['2.0.0', '2.1.0'])
  assert.deepEqual(releasedSince(releases, '2026-11-17T12:00:00Z'), [])
  assert.equal(newestRelease(releases, ''), '2026-11-17T12:00:00Z')
  assert.equal(newestRelease([], '2026-11-17T12:00:00Z'), '2026-11-17T12:00:00Z')
})
