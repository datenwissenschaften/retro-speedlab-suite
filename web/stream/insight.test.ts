import assert from 'node:assert/strict'
import { test } from 'vitest'
import { insightFacts } from './insight'
import type { Speedrun } from '@shared/types'

const run = (fields: Partial<Speedrun>): Speedrun => ({
  frames: 0,
  seconds: 0,
  frame_rate: 60,
  segments: [],
  splits: [],
  levels: [],
  reached: 'Menu',
  won: false,
  searching: 'Menu',
  stuck: null,
  updated_at: '2026-11-14T10:00:00Z',
  ...fields,
})

test('a run without feats, lab runs, knowledge or lessons has no facts', () => {
  assert.deepEqual(insightFacts(null, null, []), [])
  assert.deepEqual(insightFacts(run({ milestones: [] }), null, []), [])
})

test('the facts name the newest feat, the last lab run, what was learned and the first lesson', () => {
  const speedrun = run({
    milestones: [
      { at: '2026-11-13T17:30:57Z', kind: 'level', text: 'Stage 1 beaten in 0:21.9' },
      { at: '2026-11-14T18:14:24Z', kind: 'level', text: 'Stage 4 beaten in 0:39.4' },
    ],
    knowledge: {
      mechanics: [],
      player: null,
      enemies: [],
      powerups: [],
      levels: [],
      ram: [
        { address: '$00AA', name: 'stage', meaning: 'The stage', verified: true },
        { address: '$0410', name: 'lives', meaning: 'Lives left', verified: false },
      ],
    },
  })
  const critic = { at: '2026-11-14T10:00:00Z', runs: 3, lessons: ['Probe the RAM first', 'Keep one goal'] }
  const labRuns = [{ stamp: 'b', outcome: 'deployed' as const, minutes: 41.6, subagents: 1 }]
  assert.deepEqual(insightFacts(speedrun, critic, labRuns), [
    { label: 'Feat', text: 'Stage 4 beaten in 0:39.4 on 14 Nov' },
    { label: 'Lab', text: 'The last lab run shipped code after 42 min and 1 subagent task' },
    { label: 'Learned', text: '1 of 2 RAM values verified' },
    { label: 'Lesson', text: 'Probe the RAM first' },
  ])
})
