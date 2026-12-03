import { describe, expect, it } from 'vitest'
import { ProofFailed, proofOf, type ProofWidget } from './proof'

const widget = (payloads: (string | null)[]) => {
  const calls: string[] = []
  const stub: ProofWidget = {
    reset: () => void calls.push('reset'),
    verify: async () => {
      calls.push('verify')
      const payload = payloads.shift()
      if (payload === undefined) throw new Error('No more challenges were scripted')
      return payload === null ? null : { payload }
    },
  }
  return { stub, calls }
}

describe('The proof of work before each question', () => {
  it('solves a fresh challenge for every question', async () => {
    const { stub, calls } = widget(['first', 'second'])

    expect(await proofOf(stub)).toBe('first')
    expect(await proofOf(stub)).toBe('second')
    expect(calls).toEqual(['reset', 'verify', 'reset', 'verify'])
  })

  it('fails when the widget could not solve the challenge', async () => {
    const { stub } = widget([null])

    await expect(proofOf(stub)).rejects.toBeInstanceOf(ProofFailed)
  })
})
