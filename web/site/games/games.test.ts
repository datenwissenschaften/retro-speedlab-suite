import { describe, expect, it } from 'vitest'
import {
  behindLine,
  coverUrl,
  defaultGame,
  gameNumber,
  gamePath,
  gamesInFamily,
  genreFamilies,
  genreFamily,
  labNumber,
  openChapter,
  pickedGame,
  playUrl,
  runStatus,
  steppedIndex,
} from './games'
import { gamePageTitle } from './gamePage'
import type { LabGame, RunSummary } from './types'

const run = (won: boolean, updatedAt: string): RunSummary => ({
  won,
  seconds: 83.456,
  levels_cleared: 2,
  levels: 8,
  updated_at: updatedAt,
})

const game = (number: number, slug: string, searching: boolean, summary: RunSummary | null): LabGame => ({
  number,
  slug,
  title: slug,
  version: '1.0.0',
  released: '2026-11-14',
  genre: 'Platformer',
  pitch: 'A pitch.',
  searching,
  live: false,
  run: summary,
})

const COMET = game(1, 'comet_courier', false, run(false, '2026-11-14T10:00:00Z'))
const BLINK = game(2, 'blinkwisp', false, run(true, '2026-11-14T12:00:00Z'))
const ZENITH = game(3, 'zenith_rush', false, null)

describe('RetroSpeedLab24 games', () => {
  it('links every game to its cover and its playable page', () => {
    expect(coverUrl('blinkwisp')).toBe('https://games.retrospeedlab.com/blinkwisp/cover.png')
    expect(playUrl('blinkwisp')).toBe('https://games.retrospeedlab.com/blinkwisp/')
    expect(labNumber(ZENITH)).toBe('RetroSpeedLab24 #03')
    expect(gameNumber(ZENITH)).toBe('#03')
  })

  it('gives every game its own page that search engines can index', () => {
    expect(gamePath('blinkwisp')).toBe('/games/blinkwisp')
    expect(gamePageTitle({ ...BLINK, title: 'Blinkwisp' })).toBe('Blinkwisp: an AI speedruns this platformer')
  })

  it('tells how far each game got', () => {
    expect(runStatus({ ...ZENITH, version: '2.0.0' })).toBe('No AI record yet for 2.0')
    expect(runStatus(BLINK)).toBe('Beaten in 1:23.45')
    expect(runStatus(COMET)).toBe('2 of 8 levels cleared')
  })

  it('starts on the game on stream, else a game searched now, else the one searched last', () => {
    const searched = { ...ZENITH, searching: true }
    const streamed = { ...BLINK, searching: true, live: true }
    expect(defaultGame([COMET, searched, streamed])).toBe(streamed)
    expect(defaultGame([COMET, BLINK, searched])).toBe(searched)
    expect(defaultGame([COMET, BLINK, ZENITH])).toBe(BLINK)
    expect(defaultGame([ZENITH])).toBe(ZENITH)
    expect(defaultGame([])).toBeNull()
  })

  it('shows the requested game and never another one in its place', () => {
    expect(pickedGame([COMET, BLINK], 'comet_courier')).toBe(COMET)
    expect(pickedGame([COMET, BLINK], null)).toBe(BLINK)
    expect(pickedGame([COMET, BLINK], 'moon_miner')).toBeNull()
  })

  it('counts only what there is behind a run', () => {
    expect(behindLine(1, 0, 50)).toBe('1 lab run · 50 sprites')
    expect(behindLine(0, 12, 1)).toBe('12 notes · 1 sprite')
    expect(behindLine(0, 0, 0)).toBe('')
  })

  it('opens the chapter that matters most for the game', () => {
    expect(openChapter({ ...COMET, searching: true })).toBe('run')
    expect(openChapter(COMET)).toBe('run')
    expect(openChapter(ZENITH)).toBe('game')
  })

  it('moves through the games with the arrow keys and wraps around', () => {
    expect(steppedIndex('ArrowRight', 2, 3)).toBe(0)
    expect(steppedIndex('ArrowLeft', 0, 3)).toBe(2)
    expect(steppedIndex('ArrowDown', 0, 3)).toBe(1)
    expect(steppedIndex('End', 0, 3)).toBe(2)
    expect(steppedIndex('Home', 2, 3)).toBe(0)
    expect(steppedIndex('Enter', 1, 3)).toBeNull()
  })

  it('groups the games by the kind of game their genre names', () => {
    const shooter = { ...ZENITH, genre: 'Vertical shooter' }
    const puzzle = { ...BLINK, genre: 'Top-down action puzzle' }
    const descent = { ...COMET, slug: 'deepset', genre: 'Descent  shooter ' }
    expect(genreFamily('Grappling-hook swing platformer')).toBe('Platformer')
    expect(genreFamilies([puzzle, shooter, descent])).toEqual([
      { family: 'Shooter', count: 2 },
      { family: 'Puzzle', count: 1 },
    ])
    expect(gamesInFamily([puzzle, shooter, descent], 'Shooter')).toEqual([shooter, descent])
    expect(gamesInFamily([puzzle, shooter], null)).toEqual([puzzle, shooter])
  })
})
