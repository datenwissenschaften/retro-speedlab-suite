import { describe, expect, it } from 'vitest'
import { portrait } from './art'

describe('art', () => {
  it('gives numbered lanes the portrait of their role', () => {
    expect(portrait('scout 2')).toBe('/images/agents/agent-scout.webp')
    expect(portrait('lead')).toBe('/images/agents/agent-lead.webp')
    expect(portrait('reader')).toBeNull()
  })
})
