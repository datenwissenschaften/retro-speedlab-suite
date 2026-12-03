import assert from 'node:assert/strict'
import { test } from 'vitest'
import { freshRains, RAIN_MS, rainDrops } from './emoteRain'

const AT = Date.parse('2026-11-24T12:00:00Z')
const rain = (id: string, secondsAgo: number) => ({
  id,
  at: new Date(AT - secondsAgo * 1000).toISOString(),
  viewer: 'viewer',
  emotes: ['a.png', 'b.png'],
})

test('a rain takes turns with its emotes and every drop lands within the rain', () => {
  const drops = rainDrops(rain('r', 0), () => 0.999)
  assert.deepEqual(
    drops.slice(0, 3).map((drop) => drop.emote),
    ['a.png', 'b.png', 'a.png'],
  )
  assert.ok(drops.every((drop) => drop.left < 100 && drop.delayMs + drop.fallMs <= RAIN_MS))
  assert.equal(new Set(drops.map((drop) => drop.key)).size, drops.length)
})

test('only a new rain of the last half minute falls, so a reload never repeats one', () => {
  const rains = [rain('seen', 1), rain('old', 31), rain('new', 2)]
  assert.deepEqual(
    freshRains(rains, new Set(['seen']), AT).map((shown) => shown.id),
    ['new'],
  )
})
