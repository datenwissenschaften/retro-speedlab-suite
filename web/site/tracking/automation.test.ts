import { describe, expect, it } from 'vitest'
import { isAutomatedBrowser } from './automation'

const CHROME =
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36'
const FIREFOX = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:162.0) Gecko/20100101 Firefox/162.0'
const GOOGLEBOT =
  'Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.8127.107 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'

describe('isAutomatedBrowser', () => {
  it('lets a person in a real browser report errors', () => {
    expect(isAutomatedBrowser({ userAgent: CHROME, webdriver: false })).toBe(false)
    expect(isAutomatedBrowser({ userAgent: FIREFOX, webdriver: false })).toBe(false)
  })

  it('recognises scraping browsers whose partial engines break Vue mid-mount', () => {
    expect(isAutomatedBrowser({ userAgent: 'Lightpanda/1.0', webdriver: false })).toBe(true)
    expect(isAutomatedBrowser({ userAgent: 'Mozilla/5.0 HeadlessChrome/131.0.0.0', webdriver: false })).toBe(true)
    expect(isAutomatedBrowser({ userAgent: GOOGLEBOT, webdriver: false })).toBe(true)
  })

  it('recognises a browser driven by automation', () => {
    expect(isAutomatedBrowser({ userAgent: CHROME, webdriver: true })).toBe(true)
  })
})
