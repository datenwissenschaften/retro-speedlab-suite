import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

const SITE = 'https://www.retrospeedlab.com'
const ROBOTS = readFileSync(new URL('../public/robots.txt', import.meta.url), 'utf8')
const SITEMAP = readFileSync(new URL('../public/sitemap.xml', import.meta.url), 'utf8')
const PUBLIC_PAGES = ['/', '/how-it-works', '/progress', '/boards', '/press', '/links']

describe('crawl files', () => {
  it('points crawlers to the sitemap with an absolute URL', () => {
    expect(ROBOTS).toContain(`Sitemap: ${SITE}/sitemap.xml`)
  })

  it('lists every public page in the sitemap', () => {
    const listed = [...SITEMAP.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => match[1])
    expect(listed).toEqual(PUBLIC_PAGES.map((page) => `${SITE}${page}`))
  })
})
