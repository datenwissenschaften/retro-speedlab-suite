import { describe, expect, it, vi } from 'vitest'
import { track } from '@/tracking/analytics'
import { loadVariants } from './api'
import { useVariant } from './useVariant'

vi.mock('@/tracking/analytics', () => ({ track: vi.fn() }))
vi.mock('./api', () => ({ loadVariants: vi.fn() }))

const URL = 'https://games.retrospeedlab.com/'

describe('a shipped winner', () => {
  it('shows to the visit but sends no view, goal or tagged link', async () => {
    vi.mocked(loadVariants).mockResolvedValueOnce({ variants: {}, shipped: { cta_copy: 'beat_the_ai' } })
    const test = useVariant('cta_copy')
    test.view()
    test.goal('click')
    await new Promise((resolve) => setTimeout(resolve))

    expect(test.variant.value).toBe('beat_the_ai')
    expect(test.link(URL)).toBe(URL)
    expect(track).not.toHaveBeenCalled()
  })
})

describe("a www game page's story test", () => {
  it('rides along on the games links once the visit saw it', async () => {
    // each visit asks for its variants once, so this visit needs a fresh module
    vi.resetModules()
    const api = await import('./api')
    const visit = await import('./useVariant')
    vi.mocked(api.loadVariants).mockResolvedValue({
      variants: { game_story: 'story', play_button: 'race' },
      shipped: {},
    })
    visit.useVariant('game_story').view()
    const button = visit.useVariant('play_button')
    await new Promise((resolve) => setTimeout(resolve))

    expect(button.link(URL)).toBe(
      `${URL}?utm_source=www&utm_medium=site&utm_campaign=play_button&utm_content=race&game_story=story`,
    )
  })
})
