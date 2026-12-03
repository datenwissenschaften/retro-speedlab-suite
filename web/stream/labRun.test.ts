import assert from 'node:assert/strict'
import { test } from 'vitest'
import { accepted, actionLine, labClock, phaseTag } from './labRun'

const lab = (phase, winner) => ({
  active: true,
  until: '2026-10-27T14:00:00+00:00',
  work_until: '2026-10-27T12:00:00+00:00',
  phase,
  agents: {},
  duel: winner === null ? null : { winner, confidence: 1, scores: [] },
})

test('an action names the file only when the server shows one', () => {
  assert.equal(actionLine({ kind: 'editing', file: 'src/game/search.py' }), 'Editing src/game/search.py')
  assert.equal(actionLine({ kind: 'running', file: null }), 'Running a check')
  assert.equal(actionLine({ kind: 'unknown', file: null }), 'Working')
  assert.equal(actionLine(undefined), 'Getting started')
})

test('a change is accepted only once the run is decided in its favour', () => {
  assert.equal(accepted(lab('decided', 'claude')), true)
  assert.equal(accepted(lab('decided', 'none')), false)
  assert.equal(accepted(lab('judging', null)), false)
})

test('the phase tag tells what the lab does now and whether the change ships', () => {
  assert.equal(phaseTag(lab('working', null)), 'Working')
  assert.equal(phaseTag(lab('judging', null)), 'Testing')
  assert.equal(phaseTag(lab('decided', 'claude')), 'Shipped')
  assert.equal(phaseTag(lab('decided', null)), 'Not shipped')
})

test('the clock counts down the work budget and shows no countdown while the change is checked', () => {
  const now = new Date('2026-10-27T11:30:00+00:00')
  assert.equal(labClock(lab('working', null), now), 'Lab run · 30 min left')
  assert.equal(labClock(lab('judging', null), now), 'Checking the change: tests, replay')
})
