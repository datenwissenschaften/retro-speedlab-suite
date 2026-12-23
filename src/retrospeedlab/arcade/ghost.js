import { API, signedInPlayer } from './account.js'
import { sharedRun } from './challenge.js'

const PROGRESS_EVENT = 'speedlab:progress'
const GHOST_EVENT = 'speedlab:ghost'
const DEATHS_EVENT = 'speedlab:deaths'
const ATTEMPT_EVENT = 'speedlab:attempt'
const SWITCH_KEY = 'lab24.ghost'
const OFF = 'off'
const MOVIE = 'movie.route'
const ROUTE_NAME = 'the scripted route'
const BITS = ['B', 'SELECT', 'START', 'UP', 'DOWN', 'LEFT', 'RIGHT', 'A']
const NO_BUTTONS = '-'
const NOT_FOUND = 404
const NO_DEATHS = { level: -1, deaths: [] }
const LOCKED = ' (beat the game once to race it)'

export const packedFrame = (names) => {
  if (names === NO_BUTTONS) return 0
  return names.split('+').reduce((bits, name) => {
    const bit = BITS.indexOf(name)
    if (bit < 0) throw new Error(`The movie presses ${name}, which is no button`)
    return bits | (1 << bit)
  }, 0)
}

export const routeInputs = (text) => {
  const frames = []
  for (const line of text.split('\n').filter((step) => step.trim())) {
    const [names, count] = line.trim().split(/\s+/)
    const frame = packedFrame(names)
    for (let index = 0; index < Number(count); index += 1) frames.push(frame)
  }
  return Uint8Array.from(frames)
}

export const base64 = (bytes) => btoa(Array.from(bytes, (byte) => String.fromCharCode(byte)).join(''))

export const fastest = (movie, human) => (human !== null && human.frames < movie.frames ? human : movie)

export const hasBest = (profile, game) => profile !== null && profile.bests.some((best) => best.game === game)

const switchedOn = () => {
  try {
    return localStorage.getItem(SWITCH_KEY) !== OFF
  } catch {
    return true
  }
}

const remember = (on) => {
  try {
    if (on) localStorage.removeItem(SWITCH_KEY)
    else localStorage.setItem(SWITCH_KEY, OFF)
  } catch {
    return
  }
}

const offline = (error) => {
  if (error instanceof TypeError) return null
  throw error
}

const loaded = async (url, read) => {
  const response = await fetch(url)
  if (response.status === NOT_FOUND) return null
  if (!response.ok) throw new Error(`${url} answered ${response.status}`)
  return read(response)
}

const topRun = async (game) => {
  const vs = sharedRun(globalThis.location.search)
  if (vs !== null) {
    const shared = await loaded(`${API}/ghosts/${game}/runs/${vs}`, (response) => response.json()).catch(offline)
    if (shared !== null) return shared
  }
  const inputs = routeInputs(await loaded(MOVIE, (response) => response.text()))
  const movie = { name: ROUTE_NAME, frames: inputs.length, inputs: base64(inputs) }
  const human = await loaded(`${API}/ghosts/${game}/run`, (response) => response.json()).catch(offline)
  return fastest(movie, human)
}

const clock = (frames) => {
  const hundredths = Math.floor((frames * 100) / 60)
  const seconds = String(Math.floor(hundredths / 100) % 60).padStart(2, '0')
  return `${Math.floor(hundredths / 6000)}:${seconds}.${String(hundredths % 100).padStart(2, '0')}`
}

const sendAttempt = (game, attempt) =>
  fetch(`${API}/ghosts/${game}/attempts`, {
    method: 'POST',
    credentials: 'include',
    keepalive: true,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(attempt),
  }).catch(offline)

const ghosts = (root) => {
  const game = root.dataset.game
  const toggle = document.querySelector('[data-lab24="ghost"]')
  const label = document.querySelector('[data-lab24="ghost-name"]')
  const deaths = new Map()
  let run = null
  let level = null
  let ready = false
  let beaten = false

  const dispatch = (name, detail) => {
    if (ready) window.dispatchEvent(new CustomEvent(name, { detail }))
  }

  const showGhost = () => {
    dispatch(GHOST_EVENT, { inputs: toggle.checked && beaten && run !== null ? run.inputs : '' })
    if (!beaten) label.textContent = LOCKED
    else label.textContent = run === null ? '' : ` (${run.name}, ${clock(run.frames)})`
  }

  const showDeaths = () => {
    const shown = toggle.checked && deaths.has(level) ? { level, deaths: deaths.get(level) } : NO_DEATHS
    dispatch(DEATHS_EVENT, shown)
  }

  const loadDeaths = (wanted) => {
    if (deaths.has(wanted)) return showDeaths()
    deaths.set(wanted, [])
    loaded(`${API}/ghosts/${game}/deaths?level=${wanted}`, (response) => response.json())
      .then((spots) => deaths.set(wanted, spots ?? []))
      .then(showDeaths)
      .catch(() => deaths.delete(wanted))
  }

  const loadRun = () => {
    if (run !== null) return showGhost()
    topRun(game)
      .then((top) => (run = top))
      .then(showGhost)
      .catch(() => (label.textContent = 'The ghost is offline right now'))
  }

  const beat = () => {
    if (beaten) return
    beaten = true
    if (toggle.checked) loadRun()
    showGhost()
  }

  const progressed = (event) => {
    const progress = event.detail
    ready = true
    if (progress.unlocked || progress.won) beat()
    if (progress.frames === 0) showGhost()
    if (progress.endless || progress.level === level) return
    level = progress.level
    if (toggle.checked) loadDeaths(level)
  }

  const switched = () => {
    remember(toggle.checked)
    if (toggle.checked) {
      if (beaten) loadRun()
      if (level !== null) loadDeaths(level)
    }
    showGhost()
    showDeaths()
  }

  toggle.checked = switchedOn()
  toggle.addEventListener('change', switched)
  window.addEventListener(PROGRESS_EVENT, progressed)
  window.addEventListener(ATTEMPT_EVENT, (event) => {
    const { version, level: ended, area, x, y, frame, died } = event.detail
    sendAttempt(game, { version, level: ended, area, x, y, frame, died }).then(() => {
      if (!died || !toggle.checked) return
      deaths.delete(ended)
      loadDeaths(ended)
    })
  })
  showGhost()
  signedInPlayer().then((profile) => {
    if (hasBest(profile, game)) beat()
  })
}

const root = globalThis.document?.querySelector('.lab24-race')
if (root) ghosts(root)
