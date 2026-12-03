import { describe, expect, it } from 'vitest'
import type { LabGame } from '@/games/types'
import type { Report } from '@/types/domain'
import { devlogPosts } from './devlog'
import type { LabRunSummary } from '@shared/types'

const game = { slug: 'keytooth', title: 'Keytooth' } as LabGame

const run = (stamp: string): LabRunSummary => ({
  game: 'keytooth',
  stamp,
  outcome: 'deployed',
  cost_usd: 1,
  minutes: 30,
  turns: 10,
  subagents: 1,
  commits: 2,
  tool_errors: 0,
  progress: null,
})

const report = (name: string, headline: string): Report => ({
  id: 1,
  game: 'keytooth',
  name,
  headline,
  lines: ['A fact'],
  created: '',
  updated: '',
})

describe('devlog posts', () => {
  it('lists the runs that have a report, newest first', () => {
    const posts = devlogPosts([
      {
        game,
        runs: [run('2026-11-03T1000'), run('2026-11-04T1000'), run('2026-11-05T1000')],
        reports: [report('2026-11-03T1002.md', 'Older'), report('2026-11-04T1002.md', 'Newer')],
      },
    ])
    expect(posts.map((post) => post.headline)).toEqual(['Newer', 'Older'])
    expect(posts[0].facts).toBe('Shipped code · 30 min · 2 commits')
  })
})
