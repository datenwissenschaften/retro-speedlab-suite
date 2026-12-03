import { ranked } from './ranking.js'
import { isNew } from './release.js'

const BOARDS_EVENT = 'lab24:boards'
const grid = document.querySelector('[data-rank-surface]')
const cards = [...grid.querySelectorAll('[data-rank-item]')]
const sorts = [...document.querySelectorAll('[data-sort]')]
const genres = [...document.querySelectorAll('[data-genre]')]
let featured = cards
let chosen = 'featured'

const number = (card) => Number(card.dataset.number)
const measured = (card, key) => (key in card.dataset ? Number(card.dataset[key]) : null)
const byNumber = (first, second) => number(first) - number(second)
const byRelease = (first, second) => first.dataset.released.localeCompare(second.dataset.released) || byNumber(first, second)

const by = (key, direction) => (first, second) => {
  const [one, other] = [measured(first, key), measured(second, key)]
  if (one === null || other === null) return (one === null) - (other === null) || byNumber(first, second)
  return direction * (one - other) || byNumber(first, second)
}

const ORDERS = {
  featured: () => featured,
  newest: () => [...cards].sort((first, second) => byRelease(second, first)),
  popular: () => [...cards].sort(by('plays', -1)),
  ai: () => [...cards].sort(by('aiSeconds', 1)),
}

const arrange = () => grid.append(...ORDERS[chosen]())

const press = (buttons, pressed) => buttons.forEach((button) => button.setAttribute('aria-pressed', String(button === pressed)))

const enable = (sort, known) => {
  document.querySelector(`[data-sort="${sort}"]`).disabled = !cards.some((card) => known in card.dataset)
}

const measure = (boards) => {
  const bySlug = Object.fromEntries(boards.map((board) => [board.game, board]))
  for (const card of cards.filter((card) => card.dataset.rankItem in bySlug)) {
    const board = bySlug[card.dataset.rankItem]
    const ai = board.entries.find((entry) => entry.ai)
    if (board.plays !== null) card.dataset.plays = board.plays.all_time.campaign + board.plays.all_time.endless
    if (ai) card.dataset.aiSeconds = ai.seconds
  }
  enable('popular', 'plays')
  enable('ai', 'aiSeconds')
  arrange()
}

for (const button of sorts) {
  button.addEventListener('click', () => {
    chosen = button.dataset.sort
    press(sorts, button)
    arrange()
  })
}

for (const button of genres) {
  button.addEventListener('click', () => {
    press(genres, button)
    const genre = button.dataset.genre
    cards.forEach((card) => (card.hidden = genre !== '' && !card.dataset.genres.split(' ').includes(genre)))
  })
}

cards.forEach((card) => (card.querySelector('.new').hidden = !isNew(card.dataset.released, Date.now())))

window.addEventListener(BOARDS_EVENT, (event) => measure(event.detail))
ranked(grid).then((order) => {
  featured = order
  arrange()
})
