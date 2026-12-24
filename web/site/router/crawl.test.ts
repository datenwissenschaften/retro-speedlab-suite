import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { folderPosts } from '../../blogPages.js'
import { PAGE_HEADS } from './pages'

const SITE = 'https://www.retrospeedlab.com'
const INDEX = readFileSync(new URL('../index.html', import.meta.url), 'utf8')
const ROBOTS = readFileSync(new URL('../public/robots.txt', import.meta.url), 'utf8')
const SITEMAP = readFileSync(new URL('../public/sitemap.xml', import.meta.url), 'utf8')
const COLLECTION = readFileSync(new URL('../../../src/retrospeedlab/games/collection.yaml', import.meta.url), 'utf8')
const GAME_PAGES = [...COLLECTION.matchAll(/^ {4}slug: (\S+)$/gm)].map((match) => `/games/${match[1]}`)
// an article first published elsewhere is no canonical page of its own
const OWN_POSTS = folderPosts()
  .filter((post) => post.canonical.startsWith(SITE))
  .map((post) => `/blog/${post.slug}`)
const PUBLIC_PAGES = [
  '/',
  // each main page gets its own prebuilt head
  ...Object.keys(PAGE_HEADS),
  ...GAME_PAGES,
  '/blog',
  ...OWN_POSTS,
]

describe('crawl files', () => {
  it('points crawlers to the sitemap with an absolute URL', () => {
    expect(ROBOTS).toContain(`Sitemap: ${SITE}/sitemap.xml`)
  })

  it('finds every RetroSpeedLab24 game in the collection', () => {
    expect(GAME_PAGES).toHaveLength(24)
  })

  it('gives every main page its own description, not the home page one', () => {
    const descriptions = Object.values(PAGE_HEADS).map((head) => head.description)
    expect(new Set(descriptions).size).toBe(descriptions.length)
    for (const description of descriptions) expect(INDEX).not.toContain(description)
  })

  it('lists every public page in the sitemap', () => {
    const listed = [...SITEMAP.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => match[1])
    expect(listed).toEqual(PUBLIC_PAGES.map((page) => `${SITE}${page}`))
  })
})
