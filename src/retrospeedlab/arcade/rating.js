import { API } from './account.js'
import { visit } from './engagement.js'
import { playingTake } from './music.js'

const PROGRESS_EVENT = 'speedlab:progress'
const ASKED_KEY = 'lab24.rated.'
const ASKED = '1'
const BESIDE_THE_GAME = '(pointer: fine) and (min-aspect-ratio: 8/5) and (min-width: 1100px)'
const STARS = 5
const SHOWN_AFTER_SENDING_MS = 4000
export const CATEGORIES = ['gameplay', 'graphics', 'sound', 'controls', 'fun']
export const NO_RUN = { playing: false, campaign: false, won: false }

export const followed = (run, progress) => {
  const campaign = progress.playing && !run.playing ? !progress.endless : run.campaign
  const won = campaign && progress.won && !run.won
  const ended = campaign && run.playing && !progress.playing && !run.won
  return { run: { playing: progress.playing, campaign, won: progress.won }, ask: won || ended }
}

export const leaving = (event) => event.relatedTarget === null && event.clientY <= 0

const starred = (score) => Number.isInteger(score) && score >= 1 && score <= STARS

export const complete = (scores) => CATEGORIES.every((category) => starred(scores[category]))

export const firstAsk = (game) => {
  try {
    if (sessionStorage.getItem(`${ASKED_KEY}${game}`) === ASKED) return false
    sessionStorage.setItem(`${ASKED_KEY}${game}`, ASKED)
    return true
  } catch {
    return false
  }
}

export const keepsKeys = (button) => button.addEventListener('mousedown', (event) => event.preventDefault())

const playedTake = () => {
  const playing = playingTake()
  return playing ? `${playing.round}/${playing.take}` : null
}

export const sent = async (game, version, scores) => {
  try {
    const response = await fetch(`${API}/games/${game}/ratings`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ version, visit: visit(), ...scores, take: playedTake() }),
    })
    return response.ok
  } catch (error) {
    if (error instanceof TypeError) return false
    throw error
  }
}

const starRow = (category, scores, changed) => {
  const row = document.createElement('div')
  row.className = 'lab24-stars'
  row.setAttribute('role', 'group')
  row.setAttribute('aria-label', category)
  const label = document.createElement('span')
  label.textContent = category
  row.append(label)
  const stars = Array.from({ length: STARS }, (_, index) => {
    const star = document.createElement('button')
    star.type = 'button'
    star.textContent = '★'
    star.setAttribute('aria-label', `${category} ${index + 1} of ${STARS}`)
    star.addEventListener('click', () => {
      scores[category] = index + 1
      stars.forEach((each, other) => {
        each.setAttribute('aria-pressed', String(other === index))
        each.dataset.lit = String(other <= index)
      })
      changed()
    })
    return star
  })
  row.append(...stars)
  return row
}

const rating = (card) => {
  const game = card.dataset.game
  const part = (name) => card.querySelector(`[data-rating="${name}"]`)
  const scores = {}
  let run = NO_RUN
  let version = null

  const close = () => (card.hidden = true)
  const ask = () => {
    if (version === null || !window.matchMedia(BESIDE_THE_GAME).matches || !firstAsk(game)) return
    card.hidden = false
  }
  const send = async () => {
    part('send').disabled = true
    part('status').hidden = false
    const thanked = await sent(game, version, scores)
    part('status').textContent = thanked ? 'Thank you!' : 'The rating could not be sent right now'
    setTimeout(close, SHOWN_AFTER_SENDING_MS)
  }

  const changed = () => (part('send').disabled = !complete(scores))
  part('rows').append(...CATEGORIES.map((category) => starRow(category, scores, changed)))
  for (const button of card.querySelectorAll('button')) keepsKeys(button)
  part('send').addEventListener('click', send)
  part('later').addEventListener('click', close)
  window.addEventListener(PROGRESS_EVENT, (event) => {
    version = event.detail.version
    const next = followed(run, event.detail)
    run = next.run
    if (next.ask) ask()
  })
  document.addEventListener('mouseout', (event) => {
    if (leaving(event)) ask()
  })
}

const card = globalThis.document?.querySelector('.lab24-rating')
if (card) rating(card)
