import assert from 'node:assert/strict'
import { test } from 'vitest'
import { NEXT_SHOWS, currentShow, nextShows, showTitle, type Show } from './schedule'

const COMET = { slug: 'comet_courier', title: 'Comet Courier' }
const DRUM = { slug: 'drumfort', title: 'Drumfort' }
const SUM = { slug: 'sumspire', title: 'Sumspire' }

const show = (hour: number, bestRuns: boolean, featured: typeof COMET | null): Show => ({
  starts_at: `2026-11-16T${String(hour).padStart(2, '0')}:00:00Z`,
  ends_at: `2026-11-16T${String(hour + 2).padStart(2, '0')}:00:00Z`,
  best_runs: bestRuns,
  featured,
  games: [COMET, DRUM, SUM],
})
const SHOWS = [show(12, false, COMET), show(14, true, null), show(16, false, DRUM), show(18, false, SUM)]
const AT_THREE = new Date('2026-11-16T15:00:00Z')

test('the show on now is the one whose turn holds the clock', () => {
  assert.equal(currentShow(SHOWS, AT_THREE), SHOWS[1])
  assert.equal(currentShow(SHOWS, new Date('2026-11-16T14:00:00Z')), SHOWS[1])
  assert.equal(currentShow(SHOWS, new Date('2026-11-16T21:00:00Z')), null)
})

test('next on stream lists the turns still to start, in order', () => {
  assert.deepEqual(nextShows(SHOWS, AT_THREE, NEXT_SHOWS), [SHOWS[2], SHOWS[3]])
  assert.deepEqual(nextShows(SHOWS, new Date('2026-11-16T11:00:00Z'), NEXT_SHOWS), SHOWS.slice(0, NEXT_SHOWS))
})

test('a show is named by its game, Best runs, or every game the ranking may pick', () => {
  assert.equal(showTitle(SHOWS[0]), 'Comet Courier')
  assert.equal(showTitle(SHOWS[1]), 'Best runs')
  assert.equal(showTitle(show(20, false, null)), 'One of Comet Courier, Drumfort or Sumspire')
})
