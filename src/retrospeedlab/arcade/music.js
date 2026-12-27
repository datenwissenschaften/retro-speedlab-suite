import { track, variants } from './engagement.js'

const PROGRESS_EVENT = 'speedlab:progress'
const MUSIC_EVENT = 'speedlab:music'
// shortcut: a paused game still counts its seconds; count frames if pausing turns out common
const KEPT_SECONDS = 120
const SECOND_MS = 1000

let playing = null

export const playingTake = () => playing

export const votes = (round, take, send) => {
  const cell = `${round}|${take}`
  const goal = (name) => send('variant-goal', { experiment: round, variant: take, goal: name, cell: `${cell}|${name}` })
  let play = null

  const start = (progress) => {
    play = { voting: !progress.muted, level: progress.level, seconds: 0, muted: false, cleared: false }
    if (play.voting) send('variant-view', { experiment: round, variant: take, cell })
  }

  const progressed = (progress) => {
    if (!progress.playing || progress.endless) {
      play = null
      return
    }
    if (play === null) return start(progress)
    if (!play.voting) return
    if (progress.muted && !play.muted) {
      play.muted = true
      goal('muted')
    }
    if (progress.level > play.level && !play.cleared) {
      play.cleared = true
      goal('cleared')
    }
  }

  const tick = () => {
    if (play === null || !play.voting || play.muted || play.seconds >= KEPT_SECONDS) return
    play.seconds += 1
    if (play.seconds === KEPT_SECONDS) goal('kept')
  }

  return { progressed, tick }
}

const music = (round) => {
  let take = null
  let tested = false
  let title = false
  let vote = null

  const hand = () => {
    if (take === null || !title || vote !== null) return
    playing = { round, take }
    window.dispatchEvent(new CustomEvent(MUSIC_EVENT, { detail: { take } }))
    vote = votes(round, take, tested ? track : () => {})
  }

  window.addEventListener(PROGRESS_EVENT, (event) => {
    title = !event.detail.playing
    hand()
    if (vote !== null) vote.progressed(event.detail)
  })
  setInterval(() => {
    if (vote !== null && document.visibilityState === 'visible') vote.tick()
  }, SECOND_MS)
  variants().then((served) => {
    tested = round in served.tested
    take = served.tested[round] ?? served.shipped[round] ?? null
    hand()
  })
}

const root = globalThis.document?.querySelector('.lab24-race')
if (root?.dataset.musicRound) music(root.dataset.musicRound)
