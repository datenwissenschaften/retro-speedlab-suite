import assert from 'node:assert/strict'
import { test } from 'vitest'
import { fixedRanking, type Ranking } from '@shared/ranking'
import { parseRanking, shareFactor } from './ranking'

test('the share factor is the share against an even split, clamped between half and one and a half', () => {
  const ranking: Ranking = {
    mode: 'adaptive',
    reason: 'learned order',
    items: [
      { item: 'a', share: 0.7 },
      { item: 'b', share: 0.25 },
      { item: 'c', share: 0.05 },
    ],
  }
  assert.equal(shareFactor(ranking, 'a'), 1.5)
  assert.equal(shareFactor(ranking, 'b'), 0.75)
  assert.equal(shareFactor(ranking, 'c'), 0.5)
  assert.equal(shareFactor(ranking, 'z'), 1)
  assert.equal(shareFactor(fixedRanking('switched off'), 'a'), 1)
})

test('a ranking answer of an unknown shape is rejected', () => {
  const items = [{ item: 'run', share: 1 }]
  const answer = { surface: 'stream_scenes', mode: 'adaptive', reason: 'learned order', items }
  assert.deepEqual(parseRanking(answer), { mode: 'adaptive', reason: 'learned order', items })
  assert.throws(() => parseRanking(null))
  assert.throws(() => parseRanking({ ...answer, mode: 'greedy' }))
  assert.throws(() => parseRanking({ ...answer, items: [{ item: 'run' }] }))
})
