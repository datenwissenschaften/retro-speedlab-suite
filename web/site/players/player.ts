import { ref } from 'vue'
import { api, API_BASE_URL } from '@shared/api'
import { identify } from '@/tracking/analytics'
import type { PlayerChoices, PlayerProfile } from './types'

const CREDENTIALS = { withCredentials: true }

export const player = ref<PlayerProfile | null>(null)

const signedIn = (profile: PlayerProfile | null) => {
  player.value = profile
  if (profile !== null && profile.analytics_id !== null) identify(profile.analytics_id)
  return profile
}

export const signInUrl = (returnTo: string) =>
  `${API_BASE_URL}/auth/discord/login?${new URLSearchParams({ rd: returnTo })}`

export const shareUrl = (game: string, run: string) => `${API_BASE_URL}/share/${game}/highscores/${run}`

export const loadPlayer = async () => signedIn((await api.get<PlayerProfile | null>('/players/me', CREDENTIALS)).data)

export const choose = async (choices: PlayerChoices) =>
  signedIn((await api.put<PlayerProfile>('/players/me', choices, CREDENTIALS)).data)

export const pickTheme = async (season: string, theme: string) => {
  await api.put(`/seasons/${season}/theme`, { theme }, CREDENTIALS)
}

export const signOut = async () => {
  await api.post('/auth/logout', null, CREDENTIALS)
  signedIn(null)
}

export const deleteData = async () => {
  await api.delete('/players/me', CREDENTIALS)
  signedIn(null)
}
