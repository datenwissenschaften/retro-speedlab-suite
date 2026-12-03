import { describe, expect, it } from 'vitest'
import type { Reply } from './ask'
import { announcement, speech } from './exchange'
import { voiceOf } from './voice'

const reply = (text: string, outcome: Reply['outcome']): Reply => ({ text, outcome, queries: [], pages: [] })

describe('What the Oracle says to a reply', () => {
  it('types an answer in plain words and announces the same', () => {
    const answered = reply('**24** games, see [Games](https://docs.retrospeedlab.com/code/games.html).', 'answered')
    expect(speech(answered)).toBe('24 games, see Games.')
    expect(announcement(answered)).toBe('24 games, see Games.')
  })

  it('types the omen of a guard and announces it with the plain facts', () => {
    const limited = reply('You have asked a lot of questions. Please try again in 12 minutes.', 'rate_limited')
    expect(speech(limited)).toBe(voiceOf('rate_limited').omen)
    expect(announcement(limited)).toBe(`${voiceOf('rate_limited').omen} ${limited.text}`)
  })
})
