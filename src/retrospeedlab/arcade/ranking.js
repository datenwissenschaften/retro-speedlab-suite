import { merged, ranking, seen, track } from './engagement.js'

export const ranked = async (container) => {
  const surface = container.dataset.rankSurface
  const cards = new Map([...container.querySelectorAll('[data-rank-item]')].map((card) => [card.dataset.rankItem, card]))
  const answer = await ranking(surface)
  for (const [item, card] of cards) {
    const properties = { surface, item, arm: answer.mode, cell: `${surface}|${answer.mode}|${item}` }
    seen(card, () => track('rank-view', properties))
    card.addEventListener('click', () => track('rank-click', properties))
  }
  if (answer.mode === 'fixed') return [...cards.values()]
  return merged([...cards.keys()], answer.items.map((entry) => entry.item)).map((item) => cards.get(item))
}
