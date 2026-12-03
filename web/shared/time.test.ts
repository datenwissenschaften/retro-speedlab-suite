import { describe, expect, it, vi } from 'vitest'

describe('viewer timestamps', () => {
  it.each([
    { zone: 'Etc/Unknown', label: 'Dec 3, 23:30 UTC', day: 'Dec 3' },
    { zone: 'Africa/Johannesburg', label: 'Dec 4, 01:30 GMT+2', day: 'Dec 4' },
  ])('given viewer zone $zone, when dates render, then timestamps show $label', async ({ zone, label, day }) => {
    vi.resetModules()
    const resolvedOptions = new Intl.DateTimeFormat().resolvedOptions()
    const reportedZone = vi.spyOn(Intl.DateTimeFormat.prototype, 'resolvedOptions').mockReturnValue({
      ...resolvedOptions,
      timeZone: zone,
    })

    try {
      const { localDay, localTime, reportTitle } = await import('./time')
      const date = new Date('2026-12-03T23:30:00Z')
      expect(localTime(date)).toBe(label)
      expect(localDay(date)).toBe(day)
      expect(reportTitle('2026-12-03T2330.md')).toBe(label)
    } finally {
      reportedZone.mockRestore()
    }
  })
})
