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
export const PLAY_PROMPT = { experiment: 'play_prompt', choices: ['beat_ai', DARE] }
export const RETRY_LINE = { experiment: 'retry_line', choices: ['continue', 'my_split'] }
export const SAVE_LEVEL = { experiment: 'save_level', choices: ['save', 'board'] }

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

export const playPrompt = (wording, ai) =>
  wording === DARE ? `My record: ${clock(ai)}. Think you're faster?` : `Beat the AI's ${clock(ai)}`

// cleared levels count from 0, so a run ends on the next level, and the AI's split for it sits at that index
export const retryLine = (wording, cleared, aiSplits) => {
  const level = cleared + 1
  const ai = aiSplits[cleared]
  if (wording === 'my_split' && ai !== undefined) return `Level ${level} stopped you. I clear it at ${clock(ai)}. Continue?`
  return `Game over on level ${level}. Continue?`
}

export const saveLevelLabel = (wording, cleared) =>
  wording === 'board' ? `Put level ${cleared + 1} on the board` : `Save level ${cleared + 1}`

// cleared levels count from 0, so the level kept is the one after the last cleared
export const savedLevel = (outcome, cleared) =>
  outcome === 'saved' ? `Unlocked: level ${cleared + 1} is on the board` : `Your level ${cleared + 1} stays on the board`

// the server replays the lost run and keeps only each player's furthest level, so its answer names the level kept
// a signed-out player's run waits on the server for the Discord sign-in, which then saves it
export const saveLevel = async (game, run) => {
  const { version, frames, inputs } = run
  let response
  let answer
  try {
    response = await fetch(`${API}/highscores/${game}/levels`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ version, frames, inputs }),
    })
    answer = await response.json()
  } catch (error) {
    if (!(error instanceof TypeError || error instanceof SyntaxError)) throw error
    return { saved: false, signIn: null, text: 'The server could not be reached; try again' }
  }
  if (!response.ok) {
    return { saved: false, signIn: null, text: typeof answer.detail === 'string' ? answer.detail : 'The level could not be saved' }
  }
  if (answer.sign_in !== null) return { saved: false, signIn: answer.sign_in, text: 'Verified. On to Discord…' }
  return { saved: answer.outcome === 'saved', signIn: null, text: savedLevel(answer.outcome, answer.level) }
}

let served = null

export const abTest = async ({ experiment, choices }) => {
  if (served === null) served = variants()
  const { tested, shipped } = await served
  const variant = tested[experiment] ?? shipped[experiment] ?? choices[0]
  if (!choices.includes(variant)) throw new Error(`${experiment} has no variant ${variant}`)
  if (!(experiment in tested)) return { variant, view: () => {}, goal: () => {}, tag: (url) => url }
  const cell = `${experiment}|${variant}`
  return {
    variant,
    tag: (url) => `${url}?${new URLSearchParams({ [experiment]: variant })}`,
    view: (element) => seen(element, () => track('variant-view', { experiment, variant, cell })),
    goal: (goal) => track('variant-goal', { experiment, variant, goal, cell: `${cell}|${goal}` }),
  }
}

export const fetched = async (path) => {
  const response = await fetch(`${API}${path}`)
  if (!response.ok) throw new Error(`${path} answered ${response.status}`)
  return response.json()
}
