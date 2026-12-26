import { stopwatch } from '@shared/runtime'
import { SITE_URL } from '@/channels'

export const BOARDS_URL = `${SITE_URL}/boards`

export function recordLine(seconds: number | null): string {
  return seconds === null ? 'Not beaten yet' : `My record ${stopwatch(seconds)}`
}
