import assert from 'node:assert/strict'
import { test } from 'vitest'
import { NEXT_GAME, runDescription, waitingCard } from './gameStory'

const GAME = {
  id: 'pixel-pilgrim',
  title: 'Pixel Pilgrim',
  version: '1.0.0',
  collection: 'RetroSpeedLab24',
  category: 'Any%',
}

test('the description names the game and its category from the data', () => {
  assert.equal(
    runDescription({ game: GAME }),
    'An AI designed Pixel Pilgrim, an original 8-bit game, and an AI speedruns it (Any%) from power-on. It tries millions of inputs from save states, keeps the fastest way through every part of a level and proves the whole run by replaying it frame-exact. Then it goes looking for fewer frames. Three RetroSpeedLab24 games are searched at once and take turns live on Twitch.',
  )
  assert.equal(runDescription({ game: null }), null)
  assert.match(runDescription({ game: { ...GAME, category: null } }), /speedruns it from power-on/)
})

test('without a live run the screen announces the next game in development and waits without dots', () => {
  const card = waitingCard(null, 'Between rounds')
  assert.deepEqual(card, NEXT_GAME)
  assert.equal(card.running, false)
  assert.doesNotMatch(Object.values(card).join(' '), /Between rounds|Mega Man|Pro-Am|Snake|Darkwing|NES/)
})

test('a live run keeps the search card with its own description, even without a game or category', () => {
  const card = waitingCard({ game: { ...GAME, category: null } }, 'Searching Level 2 · round 1 of 3')
  assert.equal(card.kicker, 'Searching Level 2 · round 1 of 3')
  assert.equal(card.running, true)
  assert.match(card.copy, /An AI designed Pixel Pilgrim, an original 8-bit game, and an AI speedruns it from power-on/)
  assert.match(waitingCard({}, 'Between rounds').copy, /The whole proven run plays here/)
})
