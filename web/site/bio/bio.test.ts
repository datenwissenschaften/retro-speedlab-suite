import { describe, expect, it } from 'vitest'
import type { LabGame } from '@/games/types'
import { BIO_LINKS, liveLine } from './bio'

const game = (won: boolean | null) => ({ run: won === null ? null : { won } }) as LabGame

describe('link in bio', () => {
  it('lists the channels in bio order', () => {
    expect(BIO_LINKS.map((link) => link.label)).toEqual([
      'Play the games',
      'Watch live on Twitch',
      'Join the Discord',
      'YouTube',
      'Bluesky',
      'itch.io',
      'Press kit',
      'Docs (For Engineers)',
      'GitHub',
      'Support on Ko-fi',
    ])
  })

  it('tracks every button under its own event', () => {
    expect(new Set(BIO_LINKS.map((link) => link.event)).size).toBe(BIO_LINKS.length)
  })

  it('links to clean URLs without tracking parameters', () => {
    BIO_LINKS.forEach((link) => expect(link.href).toMatch(/^(https:\/\/[^?#]+|\/press)$/))
  })

  it('counts the games the AI has beaten', () => {
    expect(liveLine([game(true), game(false), game(null)])).toBe('1 of 3 games beaten by the AI')
  })

  it('stays calm while the API sends no games', () => {
    expect(liveLine(null)).toBe('Original 8-bit games, speedrun live by an AI')
    expect(liveLine([])).toBe('Original 8-bit games, speedrun live by an AI')
  })
})
