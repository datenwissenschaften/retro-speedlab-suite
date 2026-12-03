import { getJson, REQUEST_TIMEOUT_MS } from './liveApi'

export interface Thanks {
  id: string
  at: string
  text: string
}

export const SUPPORT_NOTE = 'Support the lab: ko-fi.com/retrospeedlab'
const NOTE_EVERY_MS = 10 * 60_000
const NOTE_SHOWN_MS = 20_000

export const supportNoteShown = (now: number, momentEndedAt: number | null) =>
  now % NOTE_EVERY_MS < NOTE_SHOWN_MS ||
  (momentEndedAt !== null && now >= momentEndedAt && now - momentEndedAt < NOTE_SHOWN_MS)

export const unseenThanks = (newestFirst: Thanks[], seen: ReadonlySet<string>) =>
  newestFirst.filter((said) => !seen.has(said.id)).reverse()

export const fetchThanks = () => getJson<Thanks[]>('/kofi/thanks', REQUEST_TIMEOUT_MS)
