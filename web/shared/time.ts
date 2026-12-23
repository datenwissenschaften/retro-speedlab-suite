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

export const stampDate = (stamp: string) =>
  new Date(`${stamp.slice(0, 10)}T${stamp.slice(11, 13)}:${stamp.slice(13, 15)}:00Z`)

export const timeIn = (zone: string, time: Date) =>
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

export const dayKeyIn = (zone: string, time: Date) =>
  new Intl.DateTimeFormat('en-CA', { year: 'numeric', month: '2-digit', day: '2-digit', timeZone: zone }).format(time)

export const localTime = (time: Date) => timeIn(VIEWER_ZONE, time)

export const localDay = (time: Date) => dayIn(VIEWER_ZONE, time)

export const reportTitle = (name: string) => localTime(stampDate(name.replace(/\.md$/, '')))
