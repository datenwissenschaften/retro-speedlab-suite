import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { BOILERPLATES, boilerplateSheet, factSheet, PALETTE } from './press'

const THEME = readFileSync(new URL('../index.css', import.meta.url), 'utf8')
const wordCount = (text: string) => text.split(/\s+/).length
const WORDS = { 'One sentence': [20, 35], 'One paragraph': [50, 75], Long: [130, 175] }

describe('press texts', () => {
  it.each(BOILERPLATES)('keeps the $label boilerplate to its length and the brand name', ({ label, text }) => {
    const [fewest, most] = WORDS[label as keyof typeof WORDS]
    expect(wordCount(text)).toBeGreaterThanOrEqual(fewest)
    expect(wordCount(text)).toBeLessThanOrEqual(most)
    expect(text.startsWith('RetroSpeedLab is a game studio run by AI agents')).toBe(true)
  })

  it('takes every palette colour from the site theme', () => {
    PALETTE.forEach((colour) => expect(THEME).toContain(colour.hex))
  })

  it('writes the fact sheet and the boilerplate sheet for the download', () => {
    expect(factSheet()).toContain('**Studio:** RetroSpeedLab: A game studio run by AI agents')
    expect(factSheet()).toContain('© Dr. Franke Datenwissenschaften OÜ')
    expect(boilerplateSheet()).toContain(`## Long\n\n${BOILERPLATES[2].text}`)
  })
})
