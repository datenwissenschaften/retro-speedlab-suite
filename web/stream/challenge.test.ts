import assert from 'node:assert/strict'
import { test } from 'vitest'
import { type Challenge } from '@shared/highscores'
import { challengeLine, shoutOutText } from './challenge'
import type { BoardEntry } from '@shared/highscores'

const AI: BoardEntry = { place: 1, name: 'RetroSpeedLab AI', ai: true, frames: 3600, seconds: 60 }
const SPEEDY: BoardEntry = { place: 2, name: 'Speedy', ai: false, frames: 3720, seconds: 62 }

const challenge = (entries: BoardEntry[]): Challenge => ({
  week: '2026-W49',
  starts: '2026-11-30T00:00:00Z',
  ends: '2026-12-07T00:00:00Z',
  board: { game: 'blinkwisp', title: 'Blinkwisp', version: '3.0.2', frame_rate: 60, humans: 0, entries, ai_splits: [] },
  previous: null,
})

test('the challenge panel names the fastest human of the week, else the AI time', () => {
  assert.equal(challengeLine(challenge([AI, SPEEDY])), 'Fastest human: Speedy 1:02.00')
  assert.equal(challengeLine(challenge([AI])), 'No human time yet · AI 1:00.00')
  assert.equal(challengeLine(challenge([])), 'No time yet · be the first')
})

test('the shout-out says when last week’s winner beat the AI', () => {
  const winner = { week: '2026-W48', game: 'comet_courier', title: 'Pip Express', name: 'Speedy', seconds: 55 }
  assert.equal(shoutOutText({ ...winner, ai_seconds: 60 }), 'Speedy won Pip Express in 0:55.00, faster than the AI')
  assert.equal(shoutOutText({ ...winner, ai_seconds: null }), 'Speedy won Pip Express in 0:55.00')
})
