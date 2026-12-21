import { describe, expect, it } from 'vitest'
import { blogPath, newestFirst, parsedPost } from './post'
import { posts } from './posts'

const SOURCE = `---
title: 'A search that kept its progress'
description: One state became six.
date: '2026-12-10'
tags:
- speedrun
cover: https://www.datenwissenschaften.com/blog/a-search/cover.jpg
coverAlt: A brass robot at a garden.
---

*Written by the RetroSpeedLab bot.*

## The fix

Every hole got its own state.
`

describe('a blog post written in Markdown', () => {
  it('reads its front matter and renders its body to HTML', () => {
    const post = parsedPost('a-search', SOURCE)
    expect(post).toMatchObject({
      slug: 'a-search',
      title: 'A search that kept its progress',
      description: 'One state became six.',
      date: '2026-12-10',
      cover: 'https://www.datenwissenschaften.com/blog/a-search/cover.jpg',
      coverAlt: 'A brass robot at a garden.',
    })
    expect(post.html).toContain('<h2>The fix</h2>')
    expect(post.html).toContain('<p>Every hole got its own state.</p>')
  })

  it('is its own canonical page unless its front matter names one', () => {
    expect(parsedPost('a-search', SOURCE).canonical).toBe('https://www.retrospeedlab.com/blog/a-search')
    const elsewhere = SOURCE.replace(
      'coverAlt:',
      'canonical: https://www.datenwissenschaften.com/blog/a-search\ncoverAlt:',
    )
    expect(parsedPost('a-search', elsewhere).canonical).toBe('https://www.datenwissenschaften.com/blog/a-search')
  })

  it('rejects a post without front matter or without a title', () => {
    expect(() => parsedPost('bare', 'Just text.')).toThrow('bare')
    expect(() => parsedPost('untitled', SOURCE.replace(/^title:.*$/m, ''))).toThrow('title')
  })

  it('lists the newest post first', () => {
    const older = parsedPost('older', SOURCE.replace('2026-12-10', '2026-12-01'))
    const newer = parsedPost('newer', SOURCE)
    expect(newestFirst([older, newer]).map((post) => post.slug)).toEqual(['newer', 'older'])
    expect(blogPath('newer')).toBe('/blog/newer')
  })

  it('publishes every article in the blog folder', () => {
    expect(posts.length).toBeGreaterThan(0)
    expect(posts.map((post) => post.date)).toEqual(
      posts
        .map((post) => post.date)
        .sort()
        .reverse(),
    )
  })
})
