import { describe, expect, it } from 'vitest'
import { controlOf, variantOf } from './variants'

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
})
