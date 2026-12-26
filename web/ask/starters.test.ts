import axios from 'axios'
import { describe, expect, it } from 'vitest'
import { POOL, loadStarters, startersOf, type Starters } from './starters'

const FOUND: Starters = { daily: 'Counterfall', titles: ['Pip Express', 'Blinkwisp', 'Counterfall'] }

// Random sources that always take the first or the last item left.
const first = () => 0
const last = () => 0.999

function client(status: number, data: Starters | null) {
  return axios.create({
    adapter: async (config) => {
      if (status !== 200) {
        const response = { data: null, status, statusText: 'Error', headers: {}, config }
        throw new axios.AxiosError('refused', 'ERR_BAD_REQUEST', config, null, response)
      }
      return { data, status, statusText: 'OK', headers: {}, config }
    },
  })
}

describe('The starter questions', () => {
  it("offers today's daily, my record in another game and one line from the pool", () => {
    expect(startersOf(FOUND, first)).toEqual([
      "How do I beat you in Counterfall, today's daily?",
      "What's your record in Pip Express?",
      POOL[0],
    ])
    expect(startersOf(FOUND, last)).toEqual([
      "How do I beat you in Counterfall, today's daily?",
      "What's your record in Blinkwisp?",
      POOL[POOL.length - 1],
    ])
  })

  it('offers three different lines from the pool while my games are unknown', () => {
    expect(startersOf(null, first)).toEqual(POOL.slice(0, 3))
    expect(new Set(startersOf(null, last)).size).toBe(3)
  })

  it("loads today's daily and my games from the ask app, or nothing when it is out of reach", async () => {
    expect(await loadStarters(client(200, FOUND))).toEqual(FOUND)
    expect(await loadStarters(client(502, null))).toBeNull()
  })
})
