import { newestFirst, parsedPost } from './post'

const SOURCES = import.meta.glob<string>('./posts/*.md', { query: '?raw', import: 'default', eager: true })

const slugOf = (path: string) => path.replace(/^\.\/posts\//, '').replace(/\.md$/, '')

export const posts = newestFirst(Object.entries(SOURCES).map(([path, source]) => parsedPost(slugOf(path), source)))

export const postOf = (slug: string) => posts.find((post) => post.slug === slug) ?? null
