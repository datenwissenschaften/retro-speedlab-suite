import { describe, expect, it, test } from 'vitest'
import assert from 'node:assert/strict'
import { fixedRanking, mergeOrder, rankedOrder, servedOrder, type Ranking } from './ranking'

const FIXED = ['machine', 'run', 'boards', 'report', 'spark']
const same = (item: string) => item

const ranking = (mode: Ranking['mode'], items: string[]): Ranking => ({
  mode,
  reason: 'test',
  items: items.map((item) => ({ item, share: 1 / items.length })),
})

const shown = (answer: Ranking) => mergeOrder(FIXED, servedOrder(answer), same)

describe('the merge rule', () => {
  it('keeps exactly the current order while the switch is off', () => {
    expect(shown(fixedRanking('switched off'))).toEqual(FIXED)
  })

  it('keeps the current order in fixed mode even when items are served', () => {
    expect(shown(ranking('fixed', ['spark', 'boards']))).toEqual(FIXED)
  })

  it('shows the served order first and appends the missing items in the current order', () => {
    expect(shown(ranking('adaptive', ['boards', 'machine']))).toEqual(['boards', 'machine', 'run', 'report', 'spark'])
  })

  it('ignores unknown and repeated served items and hides nothing', () => {
    expect(shown(ranking('holdout', ['lab', 'spark', 'spark', 'run']))).toEqual([
      'spark',
      'run',
      'machine',
      'boards',
      'report',
    ])
  })

  it('orders objects by their key', () => {
    const boards = [{ game: 'comet_courier' }, { game: 'blinkwisp' }]
    expect(mergeOrder(boards, ['blinkwisp'], (board) => board.game)).toEqual([
      { game: 'blinkwisp' },
      { game: 'comet_courier' },
    ])
  })
})

const ORDER = ['a', 'b', 'c', 'd']
const served = (mode: Ranking['mode'], items: string[]): Ranking => ({
  mode,
  reason: 'learned order',
  items: items.map((item) => ({ item, share: 1 / items.length })),
})

test('a fixed ranking keeps the fixed order', () => {
  assert.deepEqual(rankedOrder(fixedRanking('switched off'), ORDER), ORDER)
})

test('served items lead in the served order, the rest follow in the fixed order, unknown ones are dropped', () => {
  assert.deepEqual(rankedOrder(served('adaptive', ['c', 'x', 'a']), ORDER), ['c', 'a', 'b', 'd'])
  assert.deepEqual(rankedOrder(served('holdout', ['d', 'c', 'b', 'a']), ORDER), ['d', 'c', 'b', 'a'])
  assert.deepEqual(rankedOrder(served('adaptive', ['b', 'b']), ORDER), ['b', 'a', 'c', 'd'])
})
