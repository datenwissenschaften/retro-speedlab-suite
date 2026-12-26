import { describe, expect, it } from 'vitest'
import { BOARDS_URL, recordLine } from './hud'

describe('The record box of a game an answer names', () => {
  it('shows my record as a stopwatch, or that I have not beaten the game yet', () => {
    expect(recordLine(301.5)).toBe('My record 5:01.50')
    expect(recordLine(null)).toBe('Not beaten yet')
  })

  it("sends the board button to the website's boards", () => {
    expect(BOARDS_URL).toBe('https://www.retrospeedlab.com/boards')
  })
})
