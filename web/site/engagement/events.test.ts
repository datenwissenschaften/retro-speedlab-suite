import { describe, expect, it } from 'vitest'
import { rankEvent, rankLink, variantGoalEvent, variantViewEvent } from './events'

describe('the engagement events', () => {
  it('carry the rank cell as surface, arm and item', () => {
    expect(rankEvent('home_games', 'fixed', 'comet_courier')).toEqual({
      surface: 'home_games',
      item: 'comet_courier',
      arm: 'fixed',
      cell: 'home_games|fixed|comet_courier',
    })
  })

  it('carry the arm on a ranked link to the games site', () => {
    expect(rankLink('https://games.retrospeedlab.com/', 'home_sections', 'adaptive')).toBe(
      'https://games.retrospeedlab.com/?home_sections=adaptive',
    )
  })

  it('carry the variant cell as experiment and variant', () => {
    expect(variantViewEvent('cta_copy', 'beat_the_ai').cell).toBe('cta_copy|beat_the_ai')
  })

  it('carry the goal cell as experiment, variant and goal', () => {
    expect(variantGoalEvent('hero_text', 'challenge', 'click')).toEqual({
      experiment: 'hero_text',
      variant: 'challenge',
      goal: 'click',
      cell: 'hero_text|challenge|click',
    })
  })
})
