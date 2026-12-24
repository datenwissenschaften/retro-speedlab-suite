import { API } from './account.js'
import { clock, gap, slower } from './clock.js'
import { seen, track, variants } from './engagement.js'

const RUN_KEY = /^\d{1,9}-[0-9a-f]{16}$/
const VS = 'vs'
const BRAND = 'RetroSpeedLab'
const DARE = 'dare'
const RACE_GHOST = 'race_ghost'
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

export const periodLine = (board, period) => {
  const ai = board.entries.find((entry) => entry.ai)
  const human = board.entries.find((entry) => !entry.ai)
  const aiText = ai ? `Race the AI's ${clock(ai.seconds)}` : 'The AI has not won it yet'
  return `${aiText} · ${human ? `fastest human ${period} ${clock(human.seconds)}` : `no human has run it ${period}`}`
}

export const showBanner = (banner, label, board, line) => {
  const parts = Object.fromEntries([...banner.querySelectorAll('[data-part]')].map((node) => [node.dataset.part, node]))
  banner.href = `${board.game}/`
  banner.dataset.umamiEventGame = board.game
  parts.label.textContent = label
  parts.title.textContent = board.title
  parts.line.textContent = line
  banner.hidden = false
}

export const fetched = async (path) => {
  const response = await fetch(`${API}${path}`)
  if (!response.ok) throw new Error(`${path} answered ${response.status}`)
  return response.json()
}

const showDaily = async (banner) => {
  const { number, board } = await fetched('/daily')
  showBanner(banner, `Daily #${number}`, board, periodLine(board, 'today'))
}

const showWeekly = async (banner) => {
  const { board } = await fetched('/challenge')
  showBanner(banner, 'Weekly', board, periodLine(board, 'this week'))
}

const daily = globalThis.document?.querySelector('[data-challenge="daily"]')
if (daily) showDaily(daily)
const weekly = globalThis.document?.querySelector('[data-challenge="weekly"]')
if (weekly) showWeekly(weekly)
