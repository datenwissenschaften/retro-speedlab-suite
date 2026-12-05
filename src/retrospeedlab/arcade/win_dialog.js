import { seen, track, variants } from './engagement.js'

const EXPERIMENT = 'win_dialog'
const CURRENT = 'current'
const COMPACT = 'compact'

const compact = (parts) => {
  parts.win.dataset.variant = COMPACT
  parts.time.after(parts.actions, parts.status, parts.shares, parts.consent)
  for (const node of parts.win.querySelectorAll('[data-compact]')) node.textContent = node.dataset.compact
}

export const winDialog = async (parts, saved) => {
  const served = await variants()
  if (!(EXPERIMENT in served)) return
  const variant = served[EXPERIMENT]
  if (![CURRENT, COMPACT].includes(variant)) throw new Error(`${EXPERIMENT} has no variant ${variant}`)
  if (variant === COMPACT) compact(parts)
  const goal = (name) =>
    track('variant-goal', { experiment: EXPERIMENT, variant, goal: name, cell: `${EXPERIMENT}|${variant}|${name}` })
  seen(parts.win, () => track('variant-view', { experiment: EXPERIMENT, variant, cell: `${EXPERIMENT}|${variant}` }))
  parts.save.addEventListener('click', () => goal('signin'))
  if (saved) goal('saved')
}
