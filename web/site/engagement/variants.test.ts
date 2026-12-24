import { describe, expect, it } from 'vitest'
import { carriedLink, controlOf, variantLink, variantOf } from './variants'

describe('the variants', () => {
  it('take the first variant as the control', () => {
    expect(controlOf('cta_copy')).toBe('watch_live')
    expect(controlOf('hero_text')).toBe('current')
    expect(controlOf('play_button')).toBe('current')
    expect(controlOf('board_cta')).toBe('current')
  })

  it('leave an absent experiment absent', () => {
    expect(variantOf({ win_dialog: 'compact' }, 'cta_copy')).toBeNull()
  })

  it('read a served variant', () => {
    expect(variantOf({ hero_text: 'challenge' }, 'hero_text')).toBe('challenge')
  })

  it('reject an unknown variant', () => {
    expect(() => variantOf({ cta_copy: 'shout' }, 'cta_copy')).toThrow('Unknown cta_copy variant: shout')
  })

  it('tag a link to the games with the test and its variant', () => {
    expect(variantLink('https://games.retrospeedlab.com/sumspire/', 'board_cta', 'beat')).toBe(
      'https://games.retrospeedlab.com/sumspire/?utm_source=www&utm_medium=site&utm_campaign=board_cta&utm_content=beat',
    )
  })

  it('add the hero text a visit saw to a games link after its own test', () => {
    const link = variantLink('https://games.retrospeedlab.com/', 'hero_play', 'race_the_ai')
    expect(carriedLink(link, new Map([['hero_text', 'challenge']]))).toBe(
      'https://games.retrospeedlab.com/?utm_source=www&utm_medium=site&utm_campaign=hero_play&utm_content=race_the_ai&hero_text=challenge',
    )
  })

  it('leave a games link alone when the visit saw no hero text in the test', () => {
    expect(carriedLink('https://games.retrospeedlab.com/sumspire/', new Map())).toBe(
      'https://games.retrospeedlab.com/sumspire/',
    )
  })

  it('keep the hero text off links that leave for other sites', () => {
    const link = variantLink('https://www.twitch.tv/retrospeedlab', 'cta_copy', 'watch_live')
    expect(carriedLink(link, new Map([['hero_text', 'current']]))).toBe(link)
  })
})
