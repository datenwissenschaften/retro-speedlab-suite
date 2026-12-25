import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@shared/api'
import { identify } from '@/tracking/analytics'
import { deleteData, loadPlayer, pickTheme, player, signInUrl } from './player'
import type { PlayerProfile } from './types'

vi.mock('@shared/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@shared/api')>()),
  api: { get: vi.fn(), put: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))
vi.mock('@/tracking/analytics', () => ({ identify: vi.fn() }))

const profile = (analyticsId: string | null): PlayerProfile => ({
  id: 1,
  name: 'Ada',
  board_name: 'Anonymous',
  avatar_url: null,
  show_name: false,
  analytics: analyticsId !== null,
  analytics_id: analyticsId,
  since: '2026-11-26T10:00:00Z',
  bests: [],
  theme_to_pick: null,
})

describe('player', () => {
  beforeEach(() => vi.clearAllMocks())

  it('signs in with Discord and returns to the page that asked', () => {
    expect(signInUrl('https://www.retrospeedlab.com/me')).toBe(
      'https://api.retrospeedlab.com/auth/discord/login?rd=https%3A%2F%2Fwww.retrospeedlab.com%2Fme',
    )
  })

  it('identifies only a player who opted in, by the hashed id', async () => {
    vi.mocked(api.get).mockResolvedValueOnce({ data: profile(null) })
    await loadPlayer()
    expect(identify).not.toHaveBeenCalled()
    vi.mocked(api.get).mockResolvedValueOnce({ data: profile('a1b2') })
    await loadPlayer()
    expect(identify).toHaveBeenCalledWith('a1b2')
  })

  it('forgets the player once their data is deleted', async () => {
    player.value = profile(null)
    vi.mocked(api.delete).mockResolvedValueOnce({ data: null })
    await deleteData()
    expect(api.delete).toHaveBeenCalledWith('/players/me', { withCredentials: true })
    expect(player.value).toBeNull()
  })

  it("picks the season's theme as the signed-in champion", async () => {
    vi.mocked(api.put).mockResolvedValueOnce({ data: { theme: 'Lava forge' } })
    await pickTheme('2026-12', 'Lava forge')
    expect(api.put).toHaveBeenCalledWith('/seasons/2026-12/theme', { theme: 'Lava forge' }, { withCredentials: true })
  })
})
