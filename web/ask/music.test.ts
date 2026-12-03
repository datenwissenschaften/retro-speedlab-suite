import { describe, expect, it } from 'vitest'
import { MUSIC_KEY, musicWanted, rememberMusic } from './music'

const storage = () => {
  const kept = new Map<string, string>()
  return {
    getItem: (key: string) => kept.get(key) ?? null,
    setItem: (key: string, value: string) => void kept.set(key, value),
  }
}

describe('The music preference', () => {
  it('is off until the visitor turns the music on', () => {
    expect(musicWanted(storage())).toBe(false)
  })

  it('remembers the visitor’s choice', () => {
    const kept = storage()
    rememberMusic(kept, true)
    expect(musicWanted(kept)).toBe(true)
    rememberMusic(kept, false)
    expect(musicWanted(kept)).toBe(false)
    expect(kept.getItem(MUSIC_KEY)).toBe('off')
  })
})
