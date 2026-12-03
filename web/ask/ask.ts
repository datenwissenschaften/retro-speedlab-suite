import axios, { type AxiosInstance } from 'axios'
import { ASK_ORIGIN } from './origin'
import { ProofFailed } from './proof'

// The ask app refuses longer questions too; the Oracle says so before anything is sent.
export const MAX_QUESTION_CHARS = 300
export const EXAMPLES = [
  "What is the AI's record in Pip Express?",
  'How does the speedrun search work?',
  'Which game took the AI the longest to finish?',
]
export const UNAVAILABLE = 'The analyst cannot answer right now. Please try again in a moment.'
export const UNPROVEN = "Your browser's check did not pass. Please ask again."
const FORBIDDEN = 403
const DECIMALS = 2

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

export type Cell = string | number | boolean | null

export interface QueryShown {
  sql: string
  columns: string[]
  rows: Cell[][]
  truncated: boolean
}

export interface PageShown {
  title: string
  url: string
}

export interface Reply {
  text: string
  outcome: Outcome
  queries: QueryShown[]
  pages: PageShown[]
}

export const askApi: AxiosInstance = axios.create({ baseURL: `${ASK_ORIGIN}/api` })

const failed = (text: string, outcome: Outcome): Reply => ({ text, outcome, queries: [], pages: [] })

export function charactersLeft(question: string): number {
  return MAX_QUESTION_CHARS - question.length
}

export function askable(question: string): boolean {
  const text = question.trim()
  return text.length > 0 && text.length <= MAX_QUESTION_CHARS
}

export async function ask(client: AxiosInstance, question: string, prove: () => Promise<string>): Promise<Reply> {
  try {
    const altcha = await prove()
    const response = await client.post<Reply>('/ask', { question: question.trim(), altcha })
    return response.data
  } catch (error) {
    if (error instanceof ProofFailed) return failed(UNPROVEN, 'unproven')
    if (!axios.isAxiosError(error)) throw error
    if (error.response?.status === FORBIDDEN) return failed(UNPROVEN, 'unproven')
    return failed(UNAVAILABLE, 'unavailable')
  }
}

export function cell(value: Cell): string {
  if (value === null) return '–'
  if (typeof value === 'number') return value.toLocaleString('en-US', { maximumFractionDigits: DECIMALS })
  return String(value)
}
