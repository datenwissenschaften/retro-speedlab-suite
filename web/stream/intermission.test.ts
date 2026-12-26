import assert from 'node:assert/strict'
import { describe, test } from 'vitest'
import {
  INTERMISSION_AFTER_MS,
  bestRunsLine,
  bestRunsReel,
  clipOrder,
  intermissionCopy,
  intermissionLine,
  lastSearchedGame,
  onScreen,
  releaseReplay,
  replayVideo,
  restartReplay,
  rotated,
  silent,
  storyLine,
  storyVideo,
  type GameEntry,
} from './intermission'
import { type GameSpeedrun } from '@shared/types'

import { fixedRanking, type Ranking } from '@shared/ranking'

const entry = (slug: string, live: boolean, at: string | null): GameEntry => ({
  slug,
  title: slug,
  version: '2.0.0',
  pitch: '',
  released: '2026-11-14',
  live,
  run: at === null ? null : { updated_at: at, won: true, seconds: 300, levels_cleared: 6, levels: 6 },
})
const run = (runVideo: string | null, movieVideo: string | null) =>
  ({ run_video: runVideo, movie_video: movieVideo }) as GameSpeedrun

test('a game with a rendered intro has a story clip, every other game has none', () => {
  const told = { ...run('r1', null), story_video: 's1' }
  assert.equal(
    storyVideo({ game: 'comet_courier', run: told }),
    'https://api.retrospeedlab.com/games/comet_courier/story.mp4?v=s1',
  )
  assert.equal(storyVideo({ game: 'blinkwisp', run: { ...run('r1', null), story_video: null } }), null)
})

test('the story plays first while it is told, then the run takes the screen', () => {
  const video = { kind: 'run' as const, source: 'run.mp4' }
  assert.equal(onScreen(video, 'story.mp4', true), 'story.mp4')
  assert.equal(onScreen(video, 'story.mp4', false), 'run.mp4')
  assert.equal(onScreen(video, null, true), 'run.mp4')
  assert.equal(storyLine('Pip Express'), 'First the story, then my run of Pip Express')
  assert.equal(storyLine(null), 'First the story, then my run')
})

test('the stream goes to intermission once the search has been silent for the whole wait', () => {
  assert.equal(silent(0, INTERMISSION_AFTER_MS - 1), false)
  assert.equal(silent(0, INTERMISSION_AFTER_MS), true)
})

test('the live game is replayed, else the game the search reported last', () => {
  const games = [entry('a', false, '2026-11-15T10:00:00Z'), entry('b', false, '2026-11-15T12:00:00Z')]
  assert.equal(lastSearchedGame(games), 'b')
  assert.equal(lastSearchedGame([...games, entry('c', true, '2026-11-15T09:00:00Z')]), 'c')
  assert.equal(lastSearchedGame([entry('d', false, null)]), null)
})

test('the full run video is replayed before the best attempt, and nothing is made up', () => {
  assert.deepEqual(replayVideo({ game: 'comet_courier', run: run('r1', 'm1') }), {
    kind: 'run',
    source: 'https://api.retrospeedlab.com/games/comet_courier/run.mp4?v=r1',
  })
  assert.equal(replayVideo({ game: 'comet_courier', run: run(null, 'm1') })?.kind, 'movie')
  assert.equal(replayVideo({ game: 'comet_courier', run: run(null, null) }), null)
})

describe('Feature: the intermission says whether the search restarts or is paused', () => {
  test('Scenario: a short silence names what is replayed while the search restarts', () => {
    assert.equal(
      intermissionLine('Comet Courier', 'run', false),
      "The AI's search is restarting, replaying its fastest full run of Comet Courier so far",
    )
    assert.equal(
      intermissionLine(null, 'movie', false),
      "The AI's search is restarting, replaying its best attempt so far",
    )
    assert.equal(intermissionLine('Comet Courier', null, false), "The AI's search is restarting")
    assert.equal(
      intermissionCopy(false),
      "The AI's search is restarting. The stream switches back to the live search by itself as soon as it reports again.",
    )
  })

  test('Scenario: a long silence tells viewers the search is paused', () => {
    assert.equal(
      intermissionLine('Comet Courier', 'run', true),
      "The AI's search is paused, replaying its fastest full run of Comet Courier so far",
    )
    assert.equal(intermissionLine(null, 'movie', true), "The AI's search is paused, replaying its best attempt so far")
    assert.equal(intermissionLine('Comet Courier', null, true), "The AI's search is paused")
    assert.equal(
      intermissionCopy(true),
      "The AI's search is paused. The live search returns here by itself once it resumes.",
    )
  })
})

test('a fixed clip ranking replays only the game shown today', () => {
  const games = [entry('a', false, '2026-11-15T10:00:00Z'), entry('b', true, '2026-11-15T12:00:00Z')]
  assert.deepEqual(clipOrder(fixedRanking('switched off'), 'b', games), ['b'])
  assert.deepEqual(clipOrder(fixedRanking('ranking unavailable'), 'b', games), ['b'])
})

describe('Feature: the intermission always replays a run the backend has', () => {
  const games = [
    entry('floeporter', true, null),
    entry('cinderhook', false, '2026-12-13T14:00:21Z'),
    entry('quilt_night', false, '2026-12-26T19:22:25Z'),
  ]

  test('Scenario: a shown game without a run of its current version replays every game that has one', () => {
    assert.deepEqual(clipOrder(fixedRanking('switched off'), 'floeporter', games), ['cinderhook', 'quilt_night'])
    const ranking: Ranking = { mode: 'adaptive', reason: 'learned order', items: [{ item: 'quilt_night', share: 1 }] }
    assert.deepEqual(clipOrder(ranking, 'floeporter', games), ['quilt_night', 'cinderhook'])
  })

  test('Scenario: with no run anywhere the reel stays empty and the screen says so', () => {
    assert.deepEqual(clipOrder(fixedRanking('switched off'), 'floeporter', [entry('floeporter', true, null)]), [])
  })
})

test('a learned clip ranking plays its clips first, then the shown game and every other reported game', () => {
  const games = [
    entry('a', false, '2026-11-15T10:00:00Z'),
    entry('b', true, '2026-11-15T12:00:00Z'),
    entry('c', false, '2026-11-15T11:00:00Z'),
    entry('d', false, null),
  ]
  const ranking: Ranking = { mode: 'adaptive', reason: 'learned order', items: [{ item: 'c', share: 1 }] }
  assert.deepEqual(clipOrder(ranking, 'b', games), ['c', 'b', 'a'])
  assert.deepEqual(rotated(['c', 'b', 'a'], 1), ['b', 'a', 'c'])
})

test('best runs replays every game with a stored run, in collection order unless the ranking learned one', () => {
  const games = [
    entry('a', false, '2026-11-15T10:00:00Z'),
    entry('b', false, null),
    entry('c', false, '2026-11-15T11:00:00Z'),
  ]
  assert.deepEqual(bestRunsReel(fixedRanking('switched off'), games), ['a', 'c'])
  const ranking: Ranking = { mode: 'adaptive', reason: 'learned order', items: [{ item: 'c', share: 1 }] }
  assert.deepEqual(bestRunsReel(ranking, games), ['c', 'a'])
})

test('the best runs banner says it replays verified records, never a live search', () => {
  assert.equal(bestRunsLine('Drumfort', 'run'), 'Replays of verified records: the fastest full run of Drumfort')
  assert.equal(bestRunsLine('Drumfort', 'movie'), 'Replays of verified records: the best attempt of Drumfort')
  assert.equal(bestRunsLine(null, null), 'Replays of verified records')
})

test('a frozen replay reloads its video and plays it again', async () => {
  const calls: string[] = []
  const video = {
    load: () => {
      calls.push('load')
    },
    play: async () => {
      calls.push('play')
    },
  }
  await restartReplay(video)
  assert.deepEqual(calls, ['load', 'play'])
})

test('a replaced replay stops its download, so it no longer starves the replay on air', () => {
  const calls: string[] = []
  const video = {
    pause: () => {
      calls.push('pause')
    },
    removeAttribute: (name: string) => {
      calls.push(`remove ${name}`)
    },
    load: () => {
      calls.push('load')
    },
  }
  releaseReplay(video)
  assert.deepEqual(calls, ['pause', 'remove src', 'load'])
})
