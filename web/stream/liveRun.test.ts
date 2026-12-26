import assert from 'node:assert/strict'
import { describe, test } from 'vitest'
import type { GameEntry } from './intermission'
import { currentLiveRun } from './liveRun'
import type { Speedrun } from '@shared/types'

const published = (slug: string, version: string): GameEntry => ({
  slug,
  title: slug,
  version,
  pitch: '',
  released: '2026-11-14',
  live: true,
  run: null,
})
const reported = (id: string, version: string) =>
  ({ game: { id, title: id, version, collection: 'RetroSpeedLab24' } }) as Speedrun

describe('Feature: the stream only goes live with a run of the published game', () => {
  test('Scenario: a run of the published major is the live run', () => {
    const run = reported('floeporter', '3.0.2')
    assert.equal(currentLiveRun(run, [published('floeporter', '3.0.0')]), run)
  })

  test('Scenario: a run of an older major is no live run', () => {
    assert.equal(currentLiveRun(reported('floeporter', '2.0.3'), [published('floeporter', '3.0.0')]), null)
  })

  test('Scenario: a run of a game the collection does not publish is no live run', () => {
    assert.equal(currentLiveRun(reported('hourgrit', '1.0.0'), [published('floeporter', '3.0.0')]), null)
  })

  test('Scenario: no report is no live run', () => {
    assert.equal(currentLiveRun(null, [published('floeporter', '3.0.0')]), null)
  })
})
