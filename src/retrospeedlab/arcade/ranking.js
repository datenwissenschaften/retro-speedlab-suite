import { keepRankClick } from './arrival.js'
import { merged, ranking, seen, track } from './engagement.js'

const clicked = (properties) => {
  track('rank-click', properties)
  try {
    keepRankClick(sessionStorage, properties.cell)
  } catch (error) {
    console.info(`the card's click is not kept (${error.message})`)
  }
}

export const ranked = async (container) => {
  const surface = container.dataset.rankSurface
  const cards = new Map([...container.querySelectorAll('[data-rank-item]')].map((card) => [card.dataset.rankItem, card]))
  const answer = await ranking(surface)
  for (const [item, card] of cards) {
    const properties = { surface, item, arm: answer.mode, cell: `${surface}|${answer.mode}|${item}` }
    seen(card, () => track('rank-view', properties))
    card.addEventListener('click', () => clicked(properties))
  }
  if (answer.mode === 'fixed') return [...cards.values()]
  return merged([...cards.keys()], answer.items.map((entry) => entry.item)).map((item) => cards.get(item))
}
