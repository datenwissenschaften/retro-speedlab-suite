import axios from 'axios'
import { describe, expect, it } from 'vitest'
import { MAX_QUESTION_CHARS, UNAVAILABLE, UNPROVEN, ask, askable, cell, charactersLeft, type Reply } from './ask'
import { ProofFailed } from './proof'

const ANSWER: Reply = {
  text: 'Pip Express: 301.5 s.',
  outcome: 'answered',
  queries: [{ sql: 'SELECT 1', columns: ['title'], rows: [['Pip Express']], truncated: false }],
  pages: [{ title: 'Search', url: 'https://docs.retrospeedlab.com/code/search.html' }],
}

function client(status: number, data: Reply | null, sent: string[]) {
  return axios.create({
    adapter: async (config) => {
      sent.push(String(config.data))
      if (status !== 200) {
        const response = { data: null, status, statusText: 'Error', headers: {}, config }
        throw new axios.AxiosError('refused', 'ERR_BAD_REQUEST', config, null, response)
      }
      return { data, status, statusText: 'OK', headers: {}, config }
    },
  })
}

const proven = async () => 'solved-challenge'

describe('Asking the Oracle', () => {
  it('sends a trimmed question with its proof of work and shows the answer', async () => {
    const sent: string[] = []

    const reply = await ask(client(200, ANSWER, sent), "  What is the AI's record in Pip Express? ", proven)

    expect(JSON.parse(sent[0])).toEqual({
      question: "What is the AI's record in Pip Express?",
      altcha: 'solved-challenge',
    })
    expect(reply).toEqual(ANSWER)
  })

  it('says plainly when the analyst cannot be reached', async () => {
    const reply = await ask(client(502, null, []), 'How many games are there?', proven)

    expect(reply).toEqual({ text: UNAVAILABLE, outcome: 'unavailable', queries: [], pages: [] })
  })

  it('asks again later when the proof of work fails in the browser or at the app', async () => {
    const failed = async () => {
      throw new ProofFailed()
    }
    const sent: string[] = []

    expect(await ask(client(200, ANSWER, sent), 'How many games are there?', failed)).toEqual({
      text: UNPROVEN,
      outcome: 'unproven',
      queries: [],
      pages: [],
    })
    expect(sent).toEqual([])
    expect((await ask(client(403, null, []), 'How many games are there?', proven)).outcome).toBe('unproven')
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
