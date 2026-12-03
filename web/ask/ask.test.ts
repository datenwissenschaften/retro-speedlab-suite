import axios from 'axios'
import { describe, expect, it } from 'vitest'
import { MAX_QUESTION_CHARS, UNAVAILABLE, ask, askable, cell, charactersLeft, type Reply } from './ask'

const ANSWER: Reply = {
  text: 'Pip Express: 301.5 s.',
  outcome: 'answered',
  queries: [{ sql: 'SELECT 1', columns: ['title'], rows: [['Pip Express']], truncated: false }],
}

function client(status: number, data: Reply | null, sent: string[]) {
  return axios.create({
    adapter: async (config) => {
      sent.push(String(config.data))
      if (status !== 200) throw new axios.AxiosError('down', 'ERR_BAD_RESPONSE', config)
      return { data, status, statusText: 'OK', headers: {}, config }
    },
  })
}

describe('Ask me anything', () => {
  it('sends a trimmed question and shows the answer with its queries', async () => {
    const sent: string[] = []

    const reply = await ask(client(200, ANSWER, sent), "  What is the AI's record in Pip Express? ")

    expect(JSON.parse(sent[0])).toEqual({ question: "What is the AI's record in Pip Express?" })
    expect(reply).toEqual(ANSWER)
  })

  it('says politely when the analyst cannot be reached', async () => {
    const reply = await ask(client(502, null, []), 'How many games are there?')

    expect(reply).toEqual({ text: UNAVAILABLE, outcome: 'unavailable', queries: [] })
  })

  it('asks only questions with words and within the length limit', () => {
    expect(askable('   ')).toBe(false)
    expect(askable('How many games are there?')).toBe(true)
    expect(askable('a'.repeat(MAX_QUESTION_CHARS + 1))).toBe(false)
    expect(charactersLeft('a'.repeat(100))).toBe(MAX_QUESTION_CHARS - 100)
  })

  it('shows numbers readably and missing values as a dash', () => {
    expect(cell(18090)).toBe('18,090')
    expect(cell(301.456)).toBe('301.46')
    expect(cell(null)).toBe('–')
    expect(cell(true)).toBe('true')
  })
})
