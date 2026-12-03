import { describe, expect, it } from 'vitest'
import type { Outcome } from './ask'
import { voiceOf } from './voice'

const GUARDS: Outcome[] = [
  'invalid',
  'rate_limited',
  'network_limited',
  'burst',
  'hour_budget',
  'budget',
  'unavailable',
  'unproven',
]

describe("The Oracle's voice", () => {
  it('speaks an answer as it is, without an omen', () => {
    expect(voiceOf('answered')).toEqual({ answered: true, omen: null })
    expect(voiceOf('cached')).toEqual({ answered: true, omen: null })
  })

  it('wraps every guard in an omen of its own, and keeps the plain facts for the line below', () => {
    const omens = GUARDS.map((outcome) => voiceOf(outcome))
    expect(omens.every((voice) => !voice.answered && voice.omen !== null)).toBe(true)
    expect(new Set(omens.map((voice) => voice.omen)).size).toBe(GUARDS.length)
  })

  it('tells a visitor whose questions are used up that the jar rests until tomorrow', () => {
    expect(voiceOf('budget').omen).toContain('tomorrow')
  })
})
