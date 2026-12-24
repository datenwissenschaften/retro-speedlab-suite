import { readFileSync } from 'node:fs'
import { parse } from 'yaml'
import { API_BASE_URL } from './shared/api.ts'
import { GAMES_URL, SITE_URL } from './site/channels.ts'
import { gamePageTitle } from './site/games/gamePage.ts'

const COLLECTION = new URL('../src/retrospeedlab/games/collection.yaml', import.meta.url)
const SITE_NAME = 'RetroSpeedLab'
const ENTITIES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }

export const escaped = (text) => text.replace(/[&<>"']/g, (character) => ENTITIES[character])

// a function as replacement keeps a "$" in an article's text from being read as a group reference
const replaced = (html, pattern, replace) => {
  if (!pattern.test(html)) throw new Error(`index.html has no ${pattern}`)
  return html.replace(pattern, replace)
}

const withMeta = (html, attribute, key, value) =>
  replaced(html, new RegExp(`content="[^"]*"(\\s+${attribute}="${key}")`), (_, rest) => `content="${value}"${rest}`)

export const collectionGames = () => parse(readFileSync(COLLECTION, 'utf8')).games

export const seoPage = (html, { heading, description, url, canonical, body }) => {
  const title = `${heading} | ${SITE_NAME}`
  let page = replaced(html, /<title>[^<]*<\/title>/, () => `<title>${title}</title>`)
  page = replaced(page, /<link href="[^"]*" rel="canonical" \/>/, () => `<link href="${canonical}" rel="canonical" />`)
  page = withMeta(page, 'name', 'description', description)
  for (const key of ['og:title', 'twitter:title']) page = withMeta(page, 'property', key, title)
  for (const key of ['og:description', 'twitter:description']) page = withMeta(page, 'property', key, description)
  page = withMeta(page, 'property', 'og:url', url)
  return replaced(
    page,
    /(<main class="seo-fallback">)[\s\S]*?(<\/main>)/,
    (_, open, close) => `${open}\n        <h1>${heading}</h1>\n        ${body}\n      ${close}`,
  )
}

// links to the game and to the other game pages, so a crawler without JavaScript finds the whole collection
const gameLinks = (game, games) =>
  [
    `<p><a href="${GAMES_URL}/${game.slug}/">Play ${escaped(game.title)} free</a></p>`,
    '<h2>More RetroSpeedLab24 games</h2>',
    '<ul>',
    ...games
      .filter((other) => other.slug !== game.slug)
      .map((other) => `<li><a href="/games/${other.slug}">${escaped(other.title)}</a></li>`),
    '</ul>',
  ].join('\n')

// a link preview shows the game's live record card instead of the site's image
const withRecordCard = (html, game) => {
  const alt = escaped(`The AI's record on ${game.title}`)
  let page = withMeta(html, 'property', 'og:image:type', 'image/png')
  for (const key of ['og:image', 'twitter:image']) {
    page = withMeta(page, 'property', key, `${API_BASE_URL}/share/${game.slug}/record/card.png`)
  }
  for (const key of ['og:image:alt', 'twitter:image:alt']) page = withMeta(page, 'property', key, alt)
  return page
}

export const gamePage = (html, game, games) => {
  const url = `${SITE_URL}/games/${game.slug}`
  const pitch = escaped(game.pitch)
  return seoPage(withRecordCard(html, game), {
    heading: escaped(gamePageTitle(game)),
    description: pitch,
    url,
    canonical: url,
    body: `<p>${pitch}</p>\n${gameLinks(game, games)}`,
  })
}

// crawlers and link previews read a game's own head and text before any JavaScript runs
export const gamePages = () => ({
  name: 'game-pages',
  enforce: 'post',
  generateBundle(_options, bundle) {
    const index = bundle['index.html']
    const games = collectionGames()
    for (const game of games) {
      this.emitFile({ type: 'asset', fileName: `games/${game.slug}.html`, source: gamePage(index.source, game, games) })
    }
  },
})
