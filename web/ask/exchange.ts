import type { Reply } from './ask'
import { spoken } from './spoken'
import { voiceOf } from './voice'

export interface Exchange {
  id: number
  question: string
  // null while the spirit reads the data.
  reply: Reply | null
}

export function speech(reply: Reply): string {
  const voice = voiceOf(reply.outcome)
  return voice.omen === null ? spoken(reply.text) : voice.omen
}

export function announcement(reply: Reply): string {
  const voice = voiceOf(reply.outcome)
  return voice.omen === null ? spoken(reply.text) : `${voice.omen} ${reply.text}`
}
