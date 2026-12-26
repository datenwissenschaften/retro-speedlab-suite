export const API = 'https://api.retrospeedlab.com'
export const STATS_URL = 'https://www.retrospeedlab.com/me?utm_source=games&utm_medium=site&utm_campaign=games&utm_content=account'
const UMAMI_TRIES = 20
const UMAMI_WAIT_MS = 500

export const signInLink = (returnTo) => `${API}/auth/discord/login?${new URLSearchParams({ rd: returnTo })}`

export const signedInPlayer = async () => {
  try {
    const response = await fetch(`${API}/players/me`, { credentials: 'include' })
    return response.ok ? await response.json() : null
  } catch (error) {
    if (error instanceof TypeError) return null
    throw error
  }
}

export const accountLink = (profile, returnTo) =>
  profile === null
    ? { text: 'Sign in with Discord', href: signInLink(returnTo) }
    : { text: `${profile.name} · Your runs`, href: STATS_URL }

const identifyWithin = (analyticsId, tries) => {
  if (tries === 0) return
  if (window.umami) {
    window.umami.identify(analyticsId)
    return
  }
  setTimeout(() => identifyWithin(analyticsId, tries - 1), UMAMI_WAIT_MS)
}

export const identify = (profile) => {
  if (profile !== null && profile.analytics_id !== null) identifyWithin(profile.analytics_id, UMAMI_TRIES)
}
