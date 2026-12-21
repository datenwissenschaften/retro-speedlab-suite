import { marked } from 'marked'
import { parse } from 'yaml'
import { SITE_URL } from '../channels'

export interface Post {
  slug: string
  title: string
  description: string
  date: string
  cover: string
  coverAlt: string
  canonical: string
  html: string
}

const FRONT_MATTER = /^---\n([\s\S]*?)\n---\n([\s\S]*)$/
const FIELDS = ['title', 'description', 'date', 'cover', 'coverAlt'] as const

export const blogPath = (slug: string) => `/blog/${slug}`

const field = (slug: string, front: Record<string, unknown>, name: string) => {
  const value = front[name]
  if (typeof value !== 'string') throw new Error(`Post ${slug} has no ${name}`)
  return value
}

export const parsedPost = (slug: string, source: string): Post => {
  const match = FRONT_MATTER.exec(source)
  if (match === null) throw new Error(`Post ${slug} has no front matter`)
  const front = parse(match[1]) as Record<string, unknown>
  const [title, description, date, cover, coverAlt] = FIELDS.map((name) => field(slug, front, name))
  // an article first published elsewhere keeps its original page as the canonical one
  const canonical = 'canonical' in front ? field(slug, front, 'canonical') : `${SITE_URL}${blogPath(slug)}`
  const html = marked.parse(match[2], { async: false })
  return { slug, title, description, date, cover, coverAlt, canonical, html }
}

export const newestFirst = (posts: Post[]) => [...posts].sort((a, b) => b.date.localeCompare(a.date))
