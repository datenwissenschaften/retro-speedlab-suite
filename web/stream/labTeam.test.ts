import assert from 'node:assert/strict'
import { test } from 'vitest'
import { handoffLine, memberLine, memberName, recentHandoffs } from './labTeam'

const member = (state, step) => ({ name: 'scout', role: 'Measures RAM in the emulator', state, step, since: '' })

test('a team member shows its step, its role while waiting, or that it finished', () => {
  assert.equal(memberName(member('working', null)), 'Scout')
  assert.equal(memberLine(member('working', 'Reading the RAM map')), 'Reading the RAM map')
  assert.equal(memberLine(member('waiting', null)), 'Measures RAM in the emulator')
  assert.equal(memberLine(member('done', null)), 'Finished')
})

test('the newest handoffs come first and read as from → to: task', () => {
  const handoffs = ['a', 'b', 'c'].map((to) => ({ at: '', from: 'lead', to, task: 'Measure the fall' }))
  assert.deepEqual(recentHandoffs({ handoffs }).map(handoffLine), [
    'lead → c: Measure the fall',
    'lead → b: Measure the fall',
  ])
  assert.deepEqual(recentHandoffs({}), [])
})
