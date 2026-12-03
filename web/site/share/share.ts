import { API_BASE_URL } from '@shared/api'

export type ShareOutcome = 'shared' | 'copied' | 'cancelled'

export const recordShareUrl = (game: string) => `${API_BASE_URL}/share/${game}/record`

const cancelled = (error: unknown) => error instanceof DOMException && error.name === 'AbortError'

export const shareLink = async (url: string, title: string, browser: Navigator): Promise<ShareOutcome> => {
  if (typeof browser.share !== 'function') {
    await browser.clipboard.writeText(url)
    return 'copied'
  }
  try {
    await browser.share({ title, url })
    return 'shared'
  } catch (error) {
    if (cancelled(error)) return 'cancelled'
    throw error
  }
}
