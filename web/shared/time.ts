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
