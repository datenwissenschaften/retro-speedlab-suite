import { describe, expect, it } from 'vitest'
import { heroPlay } from './heroPlay'

describe("The homepage hero's Play button", () => {
  it('sends "Play free" to the games, tagged with www, hero and its label', () => {
    expect(heroPlay('play_free')).toEqual({
      label: 'Play free',
      href: 'https://games.retrospeedlab.com/?utm_source=www&utm_campaign=hero&utm_content=play_free',
    })
  })

  it('sends "Race the AI" to the games with its own label as content', () => {
    expect(heroPlay('race_the_ai')).toEqual({
      label: 'Race the AI',
      href: 'https://games.retrospeedlab.com/?utm_source=www&utm_campaign=hero&utm_content=race_the_ai',
    })
  })
})
