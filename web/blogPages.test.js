import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { blogIndexPage, blogPostPage, folderPosts } from './blogPages.js'

const INDEX = readFileSync(new URL('site/index.html', import.meta.url), 'utf8')
const POST = {
  slug: 'a-search',
  title: 'A search & its <progress>',
  description: 'One state became six.',
  date: '2026-12-10',
  tags: ['speedrun'],
  cover: 'https://www.datenwissenschaften.com/blog/a-search/cover.jpg',
  coverAlt: 'A brass robot.',
  canonical: 'https://www.datenwissenschaften.com/blog/a-search',
  html: '<h2>The fix</h2>\n<p>Every hole got its own state.</p>\n',
}
const TITLE = 'A search &amp; its &lt;progress&gt; | RetroSpeedLab'

describe('blog pages without JavaScript', () => {
  it('gives each article its title, description and canonical link', () => {
    const page = blogPostPage(INDEX, POST)
    expect(page).toContain(`<title>${TITLE}</title>`)
    expect(page).toMatch(/content="One state became six\."\s+name="description"/)
    expect(page).toContain(`<link href="${POST.canonical}" rel="canonical" />`)
    expect(page).toMatch(/content="https:\/\/www\.retrospeedlab\.com\/blog\/a-search"\s+property="og:url"/)
  })

  it('shows crawlers the whole article', () => {
    const page = blogPostPage(INDEX, POST)
    expect(page).toContain('<h1>A search &amp; its &lt;progress&gt;</h1>')
    expect(page).toContain('<p>Every hole got its own state.</p>')
    expect(page).not.toContain('How it works')
  })

  it('links every article from the blog page', () => {
    const page = blogIndexPage(INDEX, [POST])
    expect(page).toContain('<link href="https://www.retrospeedlab.com/blog" rel="canonical" />')
    expect(page).toContain('<a href="/blog/a-search">A search &amp; its &lt;progress&gt;</a>')
  })

  it('reads every article from the blog folder', () => {
    expect(folderPosts().length).toBeGreaterThan(0)
  })
})
