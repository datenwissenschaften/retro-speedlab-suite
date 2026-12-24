import { escaped, seoPage } from './gamePages.js'
import { SITE_URL } from './site/channels.ts'
import { PAGE_HEADS } from './site/router/pages.ts'

// the home page's description stands for every page without its own, as the router does in the browser
const siteDescription = (html) => {
  const match = html.match(/content="([^"]*)"\s+name="description"/)
  if (match === null) throw new Error('index.html has no description')
  return match[1]
}

export const sitePage = (html, path, head) => {
  const description = head.description === null ? siteDescription(html) : escaped(head.description)
  return seoPage(html, {
    heading: escaped(head.title),
    description,
    url: `${SITE_URL}${path}`,
    canonical: `${SITE_URL}${path}`,
    body: `<p>${description}</p>`,
  })
}

// crawlers otherwise read every main page as the home page, canonical included
export const sitePages = () => ({
  name: 'site-pages',
  enforce: 'post',
  generateBundle(_options, bundle) {
    const index = bundle['index.html'].source
    for (const [path, head] of Object.entries(PAGE_HEADS)) {
      this.emitFile({ type: 'asset', fileName: `${path.slice(1)}.html`, source: sitePage(index, path, head) })
    }
  },
})
