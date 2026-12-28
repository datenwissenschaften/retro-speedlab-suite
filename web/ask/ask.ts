import axios, { type AxiosInstance } from 'axios'
import type { AnswerStyle } from './answerStyle'
import { ASK_ORIGIN } from './origin'
import { ProofFailed } from './proof'

// The ask app refuses longer questions too; the Oracle says so before anything is sent.
export const MAX_QUESTION_CHARS = 300
// The counter shows only when a question nears the limit.
export const WARN_CHARS = 50
export const UNAVAILABLE = "I can't answer right now. Try again in a moment."
export const UNPROVEN = "Your browser's check did not pass. Ask again."
const FORBIDDEN = 403

// The ask app's outcomes, and two of the page's own: the app was unreachable, or the proof of work failed.
export type Outcome =
  | 'answered'
  | 'cached'
  | 'invalid'
  | 'rate_limited'
  | 'network_limited'
  | 'burst'
  | 'hour_budget'
  | 'budget'
  | 'unavailable'
  | 'unproven'

export interface PageShown {
  title: string
  url: string
}

// A game the answer names, with my record in it; null until I beat it.
export interface GameShown {
  slug: string
  title: string
  record_seconds: number | null
}

export interface Reply {
  text: string
  outcome: Outcome
  pages: PageShown[]
  games: GameShown[]
}

export const askApi: AxiosInstance = axios.create({ baseURL: `${ASK_ORIGIN}/api` })

const failed = (text: string, outcome: Outcome): Reply => ({ text, outcome, pages: [], games: [] })

export function charactersLeft(question: string): number {
  return MAX_QUESTION_CHARS - question.length
}

export function askable(question: string): boolean {
  const text = question.trim()
  return text.length > 0 && text.length <= MAX_QUESTION_CHARS
}

export async function ask(
  client: AxiosInstance,
  question: string,
  style: AnswerStyle,
  prove: () => Promise<string>,
): Promise<Reply> {
  try {
    const altcha = await prove()
    const response = await client.post<Reply>('/ask', { question: question.trim(), altcha, style })
    return response.data
  } catch (error) {
    if (error instanceof ProofFailed) return failed(UNPROVEN, 'unproven')
    if (!axios.isAxiosError(error)) throw error
    if (error.response?.status === FORBIDDEN) return failed(UNPROVEN, 'unproven')
    return failed(UNAVAILABLE, 'unavailable')
  }
}
