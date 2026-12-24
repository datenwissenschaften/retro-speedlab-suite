import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { sitePage } from './sitePages.js'

const INDEX = readFileSync(new URL('site/index.html', import.meta.url), 'utf8')

describe('main pages without JavaScript', () => {
  it('gives a page its own title and canonical URL instead of the home page', () => {
    const page = sitePage(INDEX, '/boards', { title: 'Humans vs the AI', description: 'Race me.' })
    expect(page).toContain('<title>Humans vs the AI | RetroSpeedLab</title>')
    expect(page).toContain('<link href="https://www.retrospeedlab.com/boards" rel="canonical" />')
    expect(page).toMatch(/content="https:\/\/www\.retrospeedlab\.com\/boards"\s+property="og:url"/)
    expect(page).toContain('<p>Race me.</p>')
  })

  it("uses a page's own description where it has one", () => {
    const page = sitePage(INDEX, '/links', { title: 'Links', description: 'Every channel & more.' })
    expect(page).toMatch(/content="Every channel &amp; more\."\s+name="description"/)
    expect(page).toContain('<h1>Links</h1>')
  })
})
