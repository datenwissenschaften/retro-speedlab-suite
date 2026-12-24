import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { collectionGames, gamePage } from './gamePages.js'

const INDEX = readFileSync(new URL('site/index.html', import.meta.url), 'utf8')
const GAME = {
  slug: 'blinkwisp',
  title: 'Blinkwisp',
  genre: 'Top-down action puzzle',
  pitch: "Nell's wisp & light <blinks>.",
}
const OTHER = { slug: 'quilt_night', title: 'Quilt & Night', genre: 'Platformer', pitch: 'Stitch.' }
const TITLE = 'Blinkwisp: an AI speedruns this top-down action puzzle | RetroSpeedLab'
const PITCH = 'Nell&#39;s wisp &amp; light &lt;blinks&gt;.'
const URL_ = 'https://www.retrospeedlab.com/games/blinkwisp'

describe('game pages without JavaScript', () => {
  const page = gamePage(INDEX, GAME, [GAME, OTHER])

  it('gives each game its own title, description and canonical URL', () => {
    expect(page).toContain(`<title>${TITLE}</title>`)
    expect(page).toMatch(new RegExp(`content="${PITCH}"\\s+name="description"`))
    expect(page).toContain(`<link href="${URL_}" rel="canonical" />`)
  })

  it('gives link previews the game instead of the home page', () => {
    for (const property of ['og:title', 'twitter:title']) {
      expect(page).toMatch(new RegExp(`content="${TITLE}"\\s+property="${property}"`))
    }
    for (const property of ['og:description', 'twitter:description']) {
      expect(page).toMatch(new RegExp(`content="${PITCH}"\\s+property="${property}"`))
    }
    expect(page).toMatch(new RegExp(`content="${URL_}"\\s+property="og:url"`))
  })

  it("shows the game's record card as the link preview image", () => {
    const card = 'https://api.retrospeedlab.com/share/blinkwisp/record/card.png'
    for (const property of ['og:image', 'twitter:image']) {
      expect(page).toMatch(new RegExp(`content="${card}"\\s+property="${property}"`))
    }
    expect(page).toMatch(/content="image\/png"\s+property="og:image:type"/)
    for (const property of ['og:image:alt', 'twitter:image:alt']) {
      expect(page).toMatch(new RegExp(`content="The AI&#39;s record on Blinkwisp"\\s+property="${property}"`))
    }
  })

  it('shows crawlers the game in the page text', () => {
    expect(page).toContain(`<h1>Blinkwisp: an AI speedruns this top-down action puzzle</h1>`)
    expect(page).toContain(`<p>${PITCH}</p>`)
    expect(page).not.toContain('How it works')
  })

  it('links crawlers to the game and to every other game page', () => {
    expect(page).toContain('<a href="https://games.retrospeedlab.com/blinkwisp/">Play Blinkwisp free</a>')
    expect(page).toContain('<a href="/games/quilt_night">Quilt &amp; Night</a>')
    expect(page).not.toContain('<a href="/games/blinkwisp">')
  })

  it('reads every RetroSpeedLab24 game from the collection', () => {
    const games = collectionGames()
    expect(games).toHaveLength(24)
    expect(games[1]).toMatchObject({ slug: 'blinkwisp', title: 'Blinkwisp', genre: 'Top-down action puzzle' })
  })
})
