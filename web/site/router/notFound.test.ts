import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { PAGE_HEADS } from './pages'

const WWW_CONF = readFileSync(new URL('../../../deploy/www/www.conf', import.meta.url), 'utf8')
const ROUTER = readFileSync(new URL('./index.ts', import.meta.url), 'utf8')
const ROUTER_PAGES = [...ROUTER.matchAll(/path: '(\/[^':]*)'/g)].map((match) => match[1])
const PREBUILT_PAGES = [...Object.keys(PAGE_HEADS), '/blog']

// the pages without a prebuilt file of their own, which the web server answers with the bare app
const appOnlyPages = () => {
  const location = /location ~ \^\/\(([^)]+)\)\?\$ \{\s*try_files \/index\.html =404;/.exec(WWW_CONF)
  if (location === null) throw new Error('www.conf has no location for the app-only pages')
  return ['/', ...location[1].split('|').map((page) => `/${page}`)]
}

describe('Feature: an unknown address is a real 404', () => {
  it('Given an address no page answers, when it is asked for, then the app shows its not-found page with a 404', () => {
    expect(WWW_CONF).toContain('error_page 404 /index.html;')
    expect(WWW_CONF).toMatch(/location \/ \{[^}]*try_files \$uri \$uri\.html =404;/)
    expect(ROUTER).toMatch(/path: '\/:pathMatch\(\.\*\)\*',\s*name: 'not-found'/)
  })

  it('Given every page of the router, when it is asked for, then a prebuilt page or the app answers it', () => {
    const appOnly = appOnlyPages()
    expect(ROUTER_PAGES.filter((page) => !PREBUILT_PAGES.includes(page) && !appOnly.includes(page))).toEqual([])
  })
})
