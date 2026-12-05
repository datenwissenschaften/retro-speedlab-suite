const EVENT = 'share'
const COPIED = 'Link copied'

const compose = (address, fields) => `${address}?${new URLSearchParams(fields)}`

const networks = ({ url, text }) => [
  { channel: 'x', label: 'X', href: compose('https://x.com/intent/post', { text, url }) },
  { channel: 'bluesky', label: 'Bluesky', href: compose('https://bsky.app/intent/compose', { text: `${text} ${url}` }) },
  { channel: 'reddit', label: 'Reddit', href: compose('https://www.reddit.com/submit', { url, title: text }) },
]

export const shareOptions = (browser, shared) => {
  const sheet = typeof browser.share === 'function' ? [{ channel: 'native', label: 'Share…', href: null }] : []
  const options = [...sheet, { channel: 'copy', label: 'Copy link', href: null }, ...networks(shared)]
  return options.map((option) => ({
    ...option,
    event: EVENT,
    data: { game: shared.game, channel: option.channel, card: shared.card },
  }))
}

const shareSheet = async ({ url, text }) => {
  try {
    await navigator.share({ title: text, text, url })
  } catch (error) {
    if (error.name !== 'AbortError') throw error
  }
}

const node = (option, shared) => {
  const link = option.href !== null
  const element = document.createElement(link ? 'a' : 'button')
  element.className = link ? 'lab24-retry' : 'lab24-share'
  element.textContent = option.label
  element.dataset.umamiEvent = option.event
  element.dataset.umamiEventGame = option.data.game
  element.dataset.umamiEventChannel = option.data.channel
  element.dataset.umamiEventCard = option.data.card
  if (link) {
    element.href = option.href
    element.target = '_blank'
    element.rel = 'noopener'
    return element
  }
  element.type = 'button'
  element.addEventListener('click', async () => {
    if (option.channel === 'native') return shareSheet(shared)
    await navigator.clipboard.writeText(shared.url)
    element.textContent = COPIED
  })
  return element
}

export const shareLinks = (shared) =>
  shareOptions(navigator, shared).flatMap((option, index) => [...(index ? [' · '] : []), node(option, shared)])
