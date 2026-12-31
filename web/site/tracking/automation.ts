// scrapers and crawlers run partial JS engines whose errors no visitor sees
const AUTOMATED_AGENT = /lightpanda|headless|bot\b|crawler|spider/i

export const isAutomatedBrowser = (browser: Pick<Navigator, 'userAgent' | 'webdriver'>) =>
  browser.webdriver || AUTOMATED_AGENT.test(browser.userAgent)
