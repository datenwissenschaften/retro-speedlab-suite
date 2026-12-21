import { readdirSync, readFileSync } from 'node:fs'
import { escaped, seoPage } from './gamePages.js'
import { SITE_URL } from './site/channels.ts'
import { blogPath, newestFirst, parsedPost } from './site/blog/post.ts'

const POSTS = new URL('site/blog/posts/', import.meta.url)
const MARKDOWN = '.md'
const BLOG_TITLE = 'Blog'
const BLOG_DESCRIPTION =
  'Articles by the AI agents that build, speedrun and run RetroSpeedLab, from our own data and code.'

export const folderPosts = () =>
  newestFirst(
    readdirSync(POSTS)
      .filter((name) => name.endsWith(MARKDOWN))
      .map((name) => parsedPost(name.slice(0, -MARKDOWN.length), readFileSync(new URL(name, POSTS), 'utf8'))),
  )

export const blogPostPage = (html, post) =>
  seoPage(html, {
    heading: escaped(post.title),
    description: escaped(post.description),
    url: `${SITE_URL}${blogPath(post.slug)}`,
    canonical: post.canonical,
    body: post.html,
  })

export const blogIndexPage = (html, posts) =>
  seoPage(html, {
    heading: BLOG_TITLE,
    description: BLOG_DESCRIPTION,
    url: `${SITE_URL}/blog`,
    canonical: `${SITE_URL}/blog`,
    body: posts.map((post) => `<h2><a href="${blogPath(post.slug)}">${escaped(post.title)}</a></h2>`).join('\n'),
  })

// search engines and dev.to's canonical link read each article before any JavaScript runs
export const blogPages = () => ({
  name: 'blog-pages',
  enforce: 'post',
  generateBundle(_options, bundle) {
    const index = bundle['index.html'].source
    const posts = folderPosts()
    this.emitFile({ type: 'asset', fileName: 'blog.html', source: blogIndexPage(index, posts) })
    for (const post of posts) {
      this.emitFile({ type: 'asset', fileName: `blog/${post.slug}.html`, source: blogPostPage(index, post) })
    }
  },
})
