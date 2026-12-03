import assert from 'node:assert/strict'
import { test } from 'vitest'
import { addressLabel, creatures, levelLabel, noteCount, spriteImage } from './knowledge'
import type { Learned } from './types'
import type { Sprite } from '@shared/types'

const sprite = (name: string, png: string): Sprite => ({ signature: name, name, png })
const SPRITES = [sprite('Pilgrim', 'cGlsZ3JpbQ=='), sprite('Bigfoot', 'YmlnZm9vdA==')]
const LEARNED: Learned = {
  knowledge: {
    mechanics: [{ title: 'Dash', text: 'A dash crosses wide gaps' }],
    player: { name: 'Pilgrim', text: 'The hero', sprite: 'Pilgrim' },
    enemies: [
      { name: 'Bigfoot', text: 'Stomps', sprite: 'Bigfoot', levels: ['Level 1', 'Level 2'] },
      { name: 'Shark', text: 'Bites', sprite: null, levels: [] },
    ],
    powerups: [{ name: 'Clock', text: 'A clock', sprite: 'missing', effect: 'More time' }],
    levels: [{ name: 'Level 1', goal: 'Ring the bell', route: 'Up', hazards: ['Water'] }],
    ram: [
      { address: '$00AA', name: 'level', meaning: 'Level number', verified: true },
      { address: '$0410', name: 'lives', meaning: 'Lives left', verified: false },
    ],
  },
  sprites: SPRITES,
}

test('every note on the game counts, the sprites do not', () => {
  const empty: Learned = {
    knowledge: { mechanics: [], player: null, enemies: [], powerups: [], levels: [], ram: [] },
    sprites: SPRITES,
  }

  assert.equal(noteCount(empty), 0)
  assert.equal(noteCount(LEARNED), 8)
})

test('every creature shows the image of its matched sprite', () => {
  const { player, enemies, powerups } = creatures(LEARNED)

  assert.deepEqual(player, {
    name: 'Pilgrim',
    text: 'The hero',
    detail: null,
    image: 'data:image/png;base64,cGlsZ3JpbQ==',
  })
  assert.equal(enemies[0].detail, 'Level 1 · Level 2')
  assert.equal(enemies[1].image, null)
  assert.equal(enemies[1].detail, null)
  assert.deepEqual([powerups[0].detail, powerups[0].image], ['More time', null])
})

test('a sprite shows as its PNG', () => {
  assert.equal(spriteImage(SPRITES[1]), 'data:image/png;base64,YmlnZm9vdA==')
})

test('level numbers and RAM addresses from the core read like the game', () => {
  assert.equal(levelLabel(0), 'Level 1')
  assert.equal(levelLabel('Bonus'), 'Bonus')
  assert.equal(addressLabel(170), '$00AA')
  assert.equal(addressLabel('$0410'), '$0410')
})
