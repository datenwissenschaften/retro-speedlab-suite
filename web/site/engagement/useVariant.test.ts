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
