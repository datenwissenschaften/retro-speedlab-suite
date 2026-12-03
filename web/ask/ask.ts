import axios, { type AxiosInstance } from 'axios'

// The ask app refuses longer questions too; the page says so before anything is sent.
export const MAX_QUESTION_CHARS = 300
export const EXAMPLES = [
  "What is the AI's record in Pip Express?",
  'Which game took the AI the longest to finish?',
  'How many highscores did humans set this month?',
]
export const UNAVAILABLE = 'The analyst cannot answer right now. Please try again in a moment.'
const DECIMALS = 2

export type Cell = string | number | boolean | null

export interface QueryShown {
  sql: string
  columns: string[]
  rows: Cell[][]
  truncated: boolean
}

export interface Reply {
  text: string
  outcome: string
  queries: QueryShown[]
}

export const askApi: AxiosInstance = axios.create({ baseURL: '/api' })

export function charactersLeft(question: string): number {
  return MAX_QUESTION_CHARS - question.length
}

export function askable(question: string): boolean {
  const text = question.trim()
  return text.length > 0 && text.length <= MAX_QUESTION_CHARS
}

export async function ask(client: AxiosInstance, question: string): Promise<Reply> {
  try {
    const response = await client.post<Reply>('/ask', { question: question.trim() })
    return response.data
  } catch (error) {
    if (axios.isAxiosError(error)) return { text: UNAVAILABLE, outcome: 'unavailable', queries: [] }
    throw error
  }
}

export function cell(value: Cell): string {
  if (value === null) return '–'
  if (typeof value === 'number') return value.toLocaleString('en-US', { maximumFractionDigits: DECIMALS })
  return String(value)
}
