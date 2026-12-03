import assert from 'node:assert/strict'
import { test } from 'vitest'
import { invitation, shownEntries } from './highscore'

const entry = (place: number, name: string, ai = false) => ({
  place,
  name,
  ai,
  frames: place * 600,
  seconds: place * 10,
})
const board = (entries: ReturnType<typeof entry>[]) => ({
  game: 'pixel-pilgrim',
  title: 'Pixel Pilgrim',
  version: '1.0.0',
  frame_rate: 60,
  humans: entries.filter((shown) => !shown.ai).length,
  entries,
  ai_splits: [],
})

test('a board without a human time invites humans to beat the AI', () => {
  const empty = 'No human time yet. Beat the AI at games.retrospeedlab.com'
  assert.equal(invitation(board([entry(1, 'RetroSpeedLab AI', true)])), empty)
  assert.equal(invitation(board([])), 'No time yet. Be the first to win at games.retrospeedlab.com')
  assert.equal(invitation(null), empty)
})

test('the top entries keep the AI row wherever it is placed', () => {
  const humans = [1, 2, 3, 4, 5].map((place) => entry(place, `Player ${place}`))
  const shown = shownEntries(board([...humans, entry(6, 'RetroSpeedLab AI', true)]))
  assert.deepEqual(
    shown.map((row) => row.place),
    [1, 2, 3, 6],
  )
  assert.equal(
    invitation(board([...humans, entry(6, 'RetroSpeedLab AI', true)])),
    'Humans lead the AI · play at games.retrospeedlab.com',
  )
})
