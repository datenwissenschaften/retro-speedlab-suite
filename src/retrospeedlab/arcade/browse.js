import { signedInPlayer } from './account.js'
import { clock } from './clock.js'
import { ranked } from './ranking.js'
import { isNew } from './release.js'

const BOARDS_EVENT = 'lab24:boards'
const NO_STAT = '--'
const UNBEATEN = 'No one has beaten me here yet. Be first.'
const BEATEN = 'A human beat my time here. Take the record.'
const grid = document.querySelector('[data-rank-surface]')
const cards = [...grid.querySelectorAll('[data-rank-item]')]
const sort = document.querySelector('[data-sort]')
const sortLabel = sort.querySelector('[data-sort-label]')
const genres = [...document.querySelectorAll('[data-genre]')]
const player = signedInPlayer()
let featured = cards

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
  featured: { label: 'Featured', needs: null, order: () => featured },
  newest: { label: 'Newest', needs: null, order: () => [...cards].sort((first, second) => byRelease(second, first)) },
  popular: { label: 'Most played', needs: 'plays', order: () => [...cards].sort(by('plays', -1)) },
  ai: { label: 'AI time', needs: 'aiSeconds', order: () => [...cards].sort(by('aiSeconds', 1)) },
}

const arrange = () => grid.append(...ORDERS[sort.dataset.sort].order())

// an order the boards have not measured yet is skipped, so every press changes the list
const sortable = (name) => ORDERS[name].needs === null || cards.some((card) => ORDERS[name].needs in card.dataset)

const nextSort = () => {
  const names = Object.keys(ORDERS).filter(sortable)
  sort.dataset.sort = names[(names.indexOf(sort.dataset.sort) + 1) % names.length]
  sortLabel.textContent = ORDERS[sort.dataset.sort].label
  arrange()
}

const tagged = (tag, text) => Object.assign(document.createElement(tag), { textContent: text })

const stat = (label, value) => {
  const box = document.createElement('div')
  box.append(tagged('dt', label), tagged('dd', value))
  return box
}

const showHud = (hud, board, best) => {
  const record = board.entries[0]
  const stats = document.createElement('dl')
  stats.append(stat('Record', record === undefined ? NO_STAT : clock(record.seconds)), stat('You', best === undefined ? NO_STAT : clock(best.seconds)))
  hud.replaceChildren(stats)
  const dare = record === undefined || record.ai ? UNBEATEN : BEATEN
  hud.after(Object.assign(tagged('p', dare), { className: 'dare' }))
}

const measure = async (boards) => {
  const bySlug = Object.fromEntries(boards.map((board) => [board.game, board]))
  const profile = await player
  const bests = profile === null ? [] : profile.bests
  for (const card of cards.filter((card) => card.dataset.rankItem in bySlug)) {
    const board = bySlug[card.dataset.rankItem]
    const ai = board.entries.find((entry) => entry.ai)
    if (board.plays !== null) card.dataset.plays = board.plays.all_time.campaign + board.plays.all_time.endless
    if (ai) card.dataset.aiSeconds = ai.seconds
    showHud(card.querySelector('[data-board]'), board, bests.find((best) => best.game === board.game))
  }
  arrange()
}

sort.addEventListener('click', nextSort)

for (const button of genres) {
  button.addEventListener('click', () => {
    genres.forEach((other) => other.setAttribute('aria-pressed', String(other === button)))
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
