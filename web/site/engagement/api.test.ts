import { describe, expect, it, vi } from 'vitest'
import { api } from '@shared/api'
import { fixedRanking } from '@shared/ranking'
import { loadRanking, loadVariants } from './api'

vi.mock('@shared/api', () => ({ api: { get: vi.fn() } }))

describe('an engagement request the browser fails without a message', () => {
  it('shows every control variant', async () => {
    vi.mocked(api.get).mockRejectedValueOnce(new Error())
    await expect(loadVariants()).resolves.toEqual({ variants: {}, shipped: {} })
  })

  it('keeps the fixed order', async () => {
    vi.mocked(api.get).mockRejectedValueOnce(new Error())
    await expect(loadRanking('home_games')).resolves.toEqual(fixedRanking('ranking unavailable'))
  })
})
