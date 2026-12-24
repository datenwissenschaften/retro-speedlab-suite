import { describe, expect, it, vi } from 'vitest'

describe('viewer time zone', () => {
  it.each([
    { zone: 'Etc/Unknown', shown: 'UTC' },
    { zone: 'Africa/Johannesburg', shown: 'Africa/Johannesburg' },
  ])('given the browser reports $zone, when times render, then they use $shown', async ({ zone, shown }) => {
    vi.resetModules()
    const resolvedOptions = new Intl.DateTimeFormat().resolvedOptions()
    const reportedZone = vi.spyOn(Intl.DateTimeFormat.prototype, 'resolvedOptions').mockReturnValue({
      ...resolvedOptions,
      timeZone: zone,
    })

    try {
      const { VIEWER_ZONE } = await import('./time')
      expect(VIEWER_ZONE).toBe(shown)
    } finally {
      reportedZone.mockRestore()
    }
  })
})
