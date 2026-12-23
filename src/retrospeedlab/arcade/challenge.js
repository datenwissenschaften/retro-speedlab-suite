import { API } from './account.js'
import { clock, gap, slower } from './clock.js'
import { seen, track, variants } from './engagement.js'

const RUN_KEY = /^\d{1,9}-[0-9a-f]{16}$/
const VS = 'vs'
const BRAND = 'RetroSpeedLab'
const DARE = 'dare'
const RACE_GHOST = 'race_ghost'
const COVER_WIDTH = 512
const COVER_HEIGHT = 480
export const SHARE_TEXT = { experiment: 'share_text', choices: ['result', DARE] }
export const CHALLENGE_LINE = { experiment: 'challenge_line', choices: ['beat_it', RACE_GHOST] }

export const sharedRun = (search) => {
  const run = new URLSearchParams(search).get(VS)
  return run !== null && RUN_KEY.test(run) ? run : null
}

export const versusAi = (seconds, ai) => {
  if (slower(seconds, ai)) return `${gap(seconds, ai)} s behind the AI`
  return slower(ai, seconds) ? `${gap(seconds, ai)} s faster than the AI` : 'tied with the AI'
}

export const shareText = (wording, daily, title, seconds, ai) => {
  const label = daily === null ? BRAND : `${BRAND} Daily #${daily}`
  const versus = ai === null ? null : versusAi(seconds, ai)
  if (wording === DARE) {
    const against = versus === null ? '' : `, ${versus},`
    return `I ran ${title} in ${clock(seconds)}${against} on ${label}. Can you beat me? 🤖`
  }
  return [label, title, clock(seconds), ...(versus === null ? [] : [`${versus} 🤖`])].join(' · ')
}

export const challengeLine = (wording, name, seconds) =>
  wording === RACE_GHOST ? `Race ${name}'s ghost: ${clock(seconds)} to beat. I'll be watching.` : `${name} ran ${clock(seconds)}. Think you can beat it?`

let served = null

export const abTest = async ({ experiment, choices }) => {
  if (served === null) served = variants()
  const assigned = await served
  if (!(experiment in assigned)) return { variant: choices[0], view: () => {}, goal: () => {} }
  const variant = assigned[experiment]
  if (!choices.includes(variant)) throw new Error(`${experiment} has no variant ${variant}`)
  const cell = `${experiment}|${variant}`
  return {
    variant,
    view: (element) => seen(element, () => track('variant-view', { experiment, variant, cell })),
    goal: (goal) => track('variant-goal', { experiment, variant, goal, cell: `${cell}|${goal}` }),
  }
}

export const dailyLine = (board) => {
  const ai = board.entries.find((entry) => entry.ai)
  const human = board.entries.find((entry) => !entry.ai)
  const aiText = ai ? `Race the AI's ${clock(ai.seconds)}` : 'The AI has not won it yet'
  return `${aiText} · ${human ? `fastest human today ${clock(human.seconds)}` : 'no human has run it today'}`
}

const showDaily = async (card) => {
  const response = await fetch(`${API}/daily`)
  if (!response.ok) throw new Error(`/daily answered ${response.status}`)
  const { number, board } = await response.json()
  const parts = Object.fromEntries([...card.querySelectorAll('[data-daily-part]')].map((node) => [node.dataset.dailyPart, node]))
  card.href = `${board.game}/`
  card.dataset.umamiEventGame = board.game
  // the cover is built here, so the first cover in the page's HTML stays the eager one of the first game card
  const cover = Object.assign(document.createElement('img'), {
    src: `${board.game}/cover.png`,
    alt: `Title screen of ${board.title}`,
    width: COVER_WIDTH,
    height: COVER_HEIGHT,
  })
  card.prepend(cover)
  parts.number.textContent = `Daily #${number}`
  parts.title.textContent = board.title
  parts.board.textContent = dailyLine(board)
  card.hidden = false
}

const card = globalThis.document?.querySelector('[data-daily]')
if (card) showDaily(card)
