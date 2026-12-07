import { readFileSync } from 'node:fs'
import { parse } from 'yaml'
import { SITE_URL } from './site/channels.ts'
import { gamePageTitle } from './site/games/gamePage.ts'

const COLLECTION = new URL('../src/retrospeedlab/games/collection.yaml', import.meta.url)
const SITE_NAME = 'RetroSpeedLab'
const ENTITIES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }

const escaped = (text) => text.replace(/[&<>"']/g, (character) => ENTITIES[character])

const replaced = (html, pattern, value) => {
  if (!pattern.test(html)) throw new Error(`index.html has no ${pattern}`)
  return html.replace(pattern, value)
}

const withMeta = (html, attribute, key, value) =>
  replaced(html, new RegExp(`content="[^"]*"(\\s+${attribute}="${key}")`), `content="${value}"$1`)

export const collectionGames = () => parse(readFileSync(COLLECTION, 'utf8')).games

export const gamePage = (html, game) => {
  const heading = escaped(gamePageTitle(game))
  const title = `${heading} | ${SITE_NAME}`
  const pitch = escaped(game.pitch)
  const url = `${SITE_URL}/games/${game.slug}`
  let page = replaced(html, /<title>[^<]*<\/title>/, `<title>${title}</title>`)
  page = replaced(page, /<link href="[^"]*" rel="canonical" \/>/, `<link href="${url}" rel="canonical" />`)
  page = withMeta(page, 'name', 'description', pitch)
  for (const key of ['og:title', 'twitter:title']) page = withMeta(page, 'property', key, title)
  for (const key of ['og:description', 'twitter:description']) page = withMeta(page, 'property', key, pitch)
  page = withMeta(page, 'property', 'og:url', url)
  return replaced(
    page,
    /(<main class="seo-fallback">)[\s\S]*?(<\/main>)/,
    `$1\n        <h1>${heading}</h1>\n        <p>${pitch}</p>\n      $2`,
  )
}

// crawlers and link previews read a game's own head and text before any JavaScript runs
export const gamePages = () => ({
  name: 'game-pages',
  enforce: 'post',
  generateBundle(_options, bundle) {
    const index = bundle['index.html']
    for (const game of collectionGames()) {
      this.emitFile({ type: 'asset', fileName: `games/${game.slug}.html`, source: gamePage(index.source, game) })
    }
  },
})
