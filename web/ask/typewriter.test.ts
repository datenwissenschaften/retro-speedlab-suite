import { describe, expect, it } from 'vitest'
import { CHAR_MS, COMMA_MS, STOP_MS, blips, revealTimes, revealedAt } from './typewriter'

describe('The Oracle types its answer', () => {
  it('types letter by letter and pauses after commas and full stops', () => {
    expect(revealTimes('Hi, yes.')).toEqual([
      CHAR_MS,
      2 * CHAR_MS,
      3 * CHAR_MS,
      4 * CHAR_MS + COMMA_MS,
      5 * CHAR_MS + COMMA_MS,
      6 * CHAR_MS + COMMA_MS,
      7 * CHAR_MS + COMMA_MS,
      8 * CHAR_MS + COMMA_MS,
    ])
    expect(revealTimes('a.')[1]).toBe(2 * CHAR_MS)
    expect(revealTimes('a. b')[2]).toBe(3 * CHAR_MS + STOP_MS)
  })

  it('shows as many letters as the time allows, and all of them at the end', () => {
    const times = revealTimes('Hello')
    expect(revealedAt(times, 0)).toBe(0)
    expect(revealedAt(times, CHAR_MS)).toBe(1)
    expect(revealedAt(times, 2.5 * CHAR_MS)).toBe(2)
    expect(revealedAt(times, 60_000)).toBe(5)
  })

  it('blips on every other letter, never on spaces or punctuation', () => {
    expect(blips('ab c,d')).toEqual([true, false, false, true, false, false])
  })
})
