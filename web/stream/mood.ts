import { portrait } from '@shared/art'
import type { TeamMember } from './types'

const LEAD = 'lead'

export type Mood = 'focused' | 'stuck' | 'record'

export const RECORD_MOOD_MS = 300000

export const moodImage = (mood: Mood) => `/images/moods/mood-${mood}.webp`

export const agentAtWork = (team: TeamMember[]) =>
  team
    .filter((member) => member.state === 'working' && portrait(member.name) !== null)
    .sort((first, second) => second.since.localeCompare(first.since))
    .at(0)?.name ?? LEAD

export const moodOf = (stuck: boolean, lastFeat: string | null, now: number): Mood => {
  if (lastFeat !== null && now - Date.parse(lastFeat) < RECORD_MOOD_MS) return 'record'
  return stuck ? 'stuck' : 'focused'
}
