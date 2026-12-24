const viewerZone = (): string => {
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone
  try {
    new Intl.DateTimeFormat('en', { timeZone: zone })
    return zone
  } catch (error) {
    if (!(error instanceof RangeError)) throw error
    return 'UTC'
  }
}

export const VIEWER_ZONE = viewerZone()

const timeIn = (zone: string, time: Date) =>
  new Intl.DateTimeFormat('en', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
    timeZone: zone,
    timeZoneName: 'short',
  }).format(time)

const dayIn = (zone: string, time: Date) =>
  new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', timeZone: zone }).format(time)

export const localTime = (time: Date) => timeIn(VIEWER_ZONE, time)

export const localDay = (time: Date) => dayIn(VIEWER_ZONE, time)
