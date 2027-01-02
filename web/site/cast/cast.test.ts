import { describe, expect, it } from 'vitest'
import { CAST, castHero, roomLine } from './cast'

describe('the cast', () => {
  it('has one hero per RetroSpeedLab24 game, in room order', () => {
    expect(CAST.map((hero) => hero.number)).toEqual(Array.from({ length: 24 }, (_, index) => index + 1))
  })

  it("reads each hero's name, story and hook from the collection", () => {
    expect(CAST[0]).toEqual({
      number: 1,
      slug: 'comet_courier',
      title: 'Pip Express',
      hero: 'Pip',
      story: 'Pip took Room 1 to be next to the post chute, and she has never once used the brakes.',
      hook: 'Pip has five minutes to keep a promise to Mrs Odd. Think you can beat her there?',
    })
  })

  it('names the room the hero lives in', () => {
    expect(roomLine(CAST[0])).toBe('Room 1 · Pip')
  })

  it("finds a game's hero by the game's slug", () => {
    expect(castHero('comet_courier')).toBe(CAST[0])
  })

  it('refuses a game that has no hero', () => {
    expect(() => castHero('unknown')).toThrow('No hero for unknown')
  })
})
