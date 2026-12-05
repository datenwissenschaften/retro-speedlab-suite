import { API, STATS_URL, accountLink, identify, signedInPlayer } from './account.js'
import { shareLinks } from './share.js'
import { dropUnsaved, keepUnsaved, unsavedRun } from './unsaved_run.js'
import { winDialog } from './win_dialog.js'

;(() => {
  const PROGRESS_EVENT = 'speedlab:progress'
  const RESTART_EVENT = 'speedlab:restart'
  const BOARDS_EVENT = 'lab24:boards'
  const TOP_PLACES = 10
  const REJECTED = 422
  const KEPT_ON_DEVICE = 'Your run is kept on this device; save it now or on your next visit'
  const TOAST_MS = 8000

  const hundredths = (seconds) => Math.floor(seconds * 100 + 1e-6)

  const clock = (seconds) => {
    const total = hundredths(seconds)
    const minutes = Math.floor(total / 6000)
    const rest = String(Math.floor((total % 6000) / 100)).padStart(2, '0')
    return `${minutes}:${rest}.${String(total % 100).padStart(2, '0')}`
  }

  const gap = (first, second) => (Math.abs(hundredths(first) - hundredths(second)) / 100).toFixed(2)

  const slower = (first, second) => hundredths(first) > hundredths(second)

  const fetchJson = async (path) => {
    const response = await fetch(`${API}${path}`)
    if (!response.ok) throw new Error(`${path} answered ${response.status}`)
    return response.json()
  }

  const element = (tag, className, text) => {
    const node = document.createElement(tag)
    node.className = className
    node.textContent = text
    return node
  }

  const boardLine = (version) => version.split('.').slice(0, 2).join('.')
  const bestKey = (game, version) => `lab24.best.${game}.${boardLine(version)}`
  const endlessKey = (game) => `lab24.endless.${game}`
  const signInKey = (game) => `lab24.signIn.${game}`

  const remember = (key, value) => {
    try {
      sessionStorage.setItem(key, value)
    } catch {
      return
    }
  }

  const remembered = (key) => {
    try {
      return sessionStorage.getItem(key)
    } catch {
      return null
    }
  }

  const storedBest = (game, version) => {
    try {
      const frames = Number(localStorage.getItem(bestKey(game, version)))
      return frames > 0 ? frames : null
    } catch {
      return null
    }
  }

  const storeBest = (game, version, frames) => {
    try {
      localStorage.setItem(bestKey(game, version), String(frames))
    } catch {
      return
    }
  }

  const storedEndless = (game) => {
    try {
      const levels = Number(localStorage.getItem(endlessKey(game)))
      return levels > 0 ? levels : null
    } catch {
      return null
    }
  }

  const storeEndless = (game, levels) => {
    try {
      localStorage.setItem(endlessKey(game), String(levels))
    } catch {
      return
    }
  }

  const counted = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`

  const levelsText = (levels) => counted(levels, 'level')

  const playsText = (plays) => {
    if (plays === null) return 'Human plays are not counted yet'
    const played = plays.all_time.campaign + plays.all_time.endless
    return `Played ${counted(played, 'time')} by humans · ${counted(plays.all_time.won, 'campaign win')}`
  }

  const endlessStatus = (unlocked, best) => {
    if (best !== null) return `Endless best: ${levelsText(best)} · Shift on the title`
    if (unlocked) return 'Endless mode unlocked: press Shift on the title'
    return 'Endless mode unlocks once you win the game'
  }

  const aiEntry = (board) => board.entries.find((entry) => entry.ai)
  const fastestHuman = (board) => board.entries.find((entry) => !entry.ai)

  const summary = (board) => {
    const ai = aiEntry(board)
    const human = fastestHuman(board)
    const aiText = ai ? `The AI ${clock(ai.seconds)}` : 'The AI has not won yet'
    const humanText = human ? `Fastest human ${clock(human.seconds)}` : 'No human on the board yet'
    return `${aiText} · ${humanText}`
  }

  const target = (board, best) => {
    const ai = aiEntry(board)
    if (best === null) {
      return ai ? `Beat the AI's ${clock(ai.seconds)}` : 'Win it to set the first time'
    }
    const ahead = board.entries.filter((entry) => entry.frames < best)
    if (ahead.length === 0) return `Your best ${clock(best / board.frame_rate)} beats the whole board`
    const next = ahead[ahead.length - 1]
    return `${gap(best / board.frame_rate, next.seconds)} s to beat #${next.place}`
  }

  const place = (board, frames) => 1 + board.entries.filter((entry) => entry.frames <= frames).length

  const fillCards = async (cards, plays) => {
    const boards = await fetchJson('/highscores')
    const bySlug = Object.fromEntries(boards.map((board) => [board.game, board]))
    for (const card of cards) {
      card.textContent = card.dataset.board in bySlug ? summary(bySlug[card.dataset.board]) : ''
    }
    for (const line of plays) {
      line.textContent = line.dataset.plays in bySlug ? playsText(bySlug[line.dataset.plays].plays) : ''
    }
    window.dispatchEvent(new CustomEvent(BOARDS_EVENT, { detail: boards }))
  }

  const listEntries = (list, board) => {
    list.replaceChildren(
      ...board.entries.map((entry) => {
        const row = element('li', entry.ai ? 'lab24-ai' : '', '')
        row.append(
          element('span', 'lab24-place', `#${entry.place}`),
          element('span', 'lab24-name', entry.name),
          element('span', 'lab24-clock', clock(entry.seconds)),
        )
        return row
      }),
    )
  }

  const race = (root) => {
    const game = root.dataset.game
    const parts = Object.fromEntries(
      [...document.querySelectorAll('[data-lab24]')].map((node) => [node.dataset.lab24, node]),
    )
    let board = null
    let run = null
    let shown = null
    let version = null
    let offered = false
    let unlocked = false
    let endlessPlayed = false

    const showEndless = () => {
      parts.endless.textContent = endlessStatus(unlocked, storedEndless(game))
    }

    const showEndlessRun = (progress) => {
      const best = storedEndless(game)
      const record = progress.level > 0 && (best === null || progress.level > best)
      if (record) storeEndless(game, progress.level)
      parts.split.hidden = false
      parts.split.className = record ? 'lab24-split lab24-ahead' : 'lab24-split'
      const cleared = `Endless · ${levelsText(progress.level)} cleared`
      if (record) parts.split.textContent = `${cleared} · a new endless best`
      else parts.split.textContent = best === null ? cleared : `${cleared} · your best ${levelsText(best)}`
      showEndless()
    }

    const showBoard = () => {
      parts.summary.textContent = summary(board)
      parts.plays.textContent = playsText(board.plays)
      parts.target.textContent = target(board, storedBest(game, board.version))
      listEntries(parts.entries, board)
    }

    const showSplit = (progress) => {
      const seconds = progress.frames / board.frame_rate
      const ai = board.ai_splits[progress.level - 1]
      parts.split.hidden = false
      parts.split.className = 'lab24-split'
      if (ai === undefined) {
        parts.split.textContent = `Level ${progress.level} cleared at ${clock(seconds)}`
        return
      }
      const behind = slower(seconds, ai)
      parts.split.classList.add(behind ? 'lab24-behind' : 'lab24-ahead')
      const versus = behind ? `+${gap(seconds, ai)} behind` : `−${gap(seconds, ai)} ahead of`
      parts.split.textContent = `Level ${progress.level} · ${versus} the AI`
    }

    const fact = (text, mood) => element('li', mood, text)

    const placeFact = (frames) => {
      const taken = place(board, frames)
      return fact(taken <= TOP_PLACES || board.humans < TOP_PLACES ? `That takes #${taken} on the board` : `Outside the top ${TOP_PLACES}`, '')
    }

    const openDialog = (shownRun, facts, unsaved) => {
      shown = shownRun
      parts.time.textContent = clock(shownRun.frames / board.frame_rate)
      parts.facts.replaceChildren(...facts)
      parts.again.hidden = unsaved
      parts.discard.hidden = !unsaved
      parts.share.hidden = false
      parts.share.disabled = false
      parts.shares.hidden = true
      parts.shares.replaceChildren()
      parts.win.hidden = false
    }

    const showUnsaved = (unsaved) => {
      const note = fact('A win from an earlier visit is not on the board yet. Nothing is sent until you save it.', '')
      openDialog(unsaved, [note, placeFact(unsaved.frames)], true)
      parts.status.hidden = true
      parts.save.hidden = false
      parts.save.disabled = false
    }

    const offerUnsaved = () => {
      if (offered || board === null || version === null) return
      offered = true
      const unsaved = unsavedRun(game, version)
      if (unsaved !== null) showUnsaved(unsaved)
    }

    const showWin = (progress, unlocking) => {
      const seconds = progress.frames / board.frame_rate
      const best = storedBest(game, progress.version)
      const ai = aiEntry(board)
      const facts = [placeFact(progress.frames)]
      if (ai) {
        const behind = slower(seconds, ai.seconds)
        const versus = behind ? `+${gap(seconds, ai.seconds)} s behind the AI` : `${gap(seconds, ai.seconds)} s faster than the AI`
        facts.push(fact(versus, behind ? 'lab24-behind' : 'lab24-ahead'))
      }
      if (best === null || progress.frames < best) {
        const improvement = best === null ? 'Your first win here' : `New personal best by ${gap(best / board.frame_rate, seconds)} s`
        facts.push(fact(improvement, 'lab24-ahead'))
        storeBest(game, progress.version, progress.frames)
      } else {
        facts.push(fact(`+${gap(seconds, best / board.frame_rate)} s behind your best`, 'lab24-behind'))
      }
      if (unlocking) facts.push(fact('Endless mode unlocked: press Shift on the title', 'lab24-ahead'))
      openDialog(progress, facts, false)
      parts.status.hidden = !endlessPlayed
      parts.status.textContent = endlessPlayed ? 'This run played endless mode first, so it cannot be saved. Press R for a timed run from power-on.' : ''
      parts.save.hidden = endlessPlayed
      parts.save.disabled = endlessPlayed
      parts.share.hidden = endlessPlayed
      showBoard()
    }

    const save = async () => {
      parts.save.disabled = true
      parts.status.hidden = false
      parts.status.textContent = 'The server is replaying your inputs…'
      const body = { version: shown.version, frames: shown.frames, inputs: shown.inputs }
      let response
      let answer
      try {
        response = await fetch(`${API}/highscores/${game}/runs`, {
          method: 'POST',
          credentials: 'include',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        })
        answer = await response.json()
      } catch (error) {
        if (!(error instanceof TypeError || error instanceof SyntaxError)) throw error
        parts.status.textContent = `The server could not be reached. ${KEPT_ON_DEVICE}`
        parts.save.disabled = false
        return
      }
      if (!response.ok) {
        const detail = typeof answer.detail === 'string' ? answer.detail : 'The run could not be saved'
        if (response.status === REJECTED) dropUnsaved(game)
        parts.status.textContent = response.status === REJECTED ? detail : `${detail}. ${KEPT_ON_DEVICE}`
        parts.save.disabled = false
        return
      }
      if (answer.saved !== null) {
        parts.win.hidden = true
        welcomeBack(new URLSearchParams({ highscore: answer.saved.outcome, place: answer.saved.place, run: answer.saved.run }))
        loadBoard()
        return
      }
      parts.status.textContent = 'Verified. On to Discord…'
      remember(signInKey(game), answer.sign_in)
      window.location.href = answer.sign_in
    }

    const tryAgain = () => {
      parts.win.hidden = true
      window.dispatchEvent(new Event(RESTART_EVENT))
    }

    const discard = () => {
      dropUnsaved(game)
      shown = null
      parts.win.hidden = true
    }

    const shareWin = async () => {
      parts.share.disabled = true
      parts.status.hidden = false
      parts.status.textContent = 'The server is replaying your inputs…'
      const body = { version: shown.version, frames: shown.frames, inputs: shown.inputs }
      let response
      let answer
      try {
        response = await fetch(`${API}/share/${game}/runs`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        })
        answer = await response.json()
      } catch (error) {
        if (!(error instanceof TypeError || error instanceof SyntaxError)) throw error
        parts.status.textContent = 'The server could not be reached. Try again in a minute.'
        parts.share.disabled = false
        return
      }
      if (!response.ok) {
        parts.status.textContent = typeof answer.detail === 'string' ? answer.detail : 'The run could not be shared'
        parts.share.disabled = false
        return
      }
      parts.status.hidden = true
      parts.share.hidden = true
      parts.shares.replaceChildren(...shareLinks({ game, card: 'run', url: answer.url, text: answer.text }))
      parts.shares.hidden = false
    }

    const highscoreLinks = (run, place) => {
      const url = `${API}/share/${game}/highscores/${run}`
      const links = shareLinks({ game, card: 'highscore', url, text: `I'm #${place} on the ${root.dataset.title} board` })
      for (const link of links) {
        if (typeof link !== 'string') link.addEventListener('click', () => setTimeout(() => (parts.toast.hidden = true), TOAST_MS))
      }
      return links
    }

    const loadBoard = () =>
      fetchJson(`/highscores/${game}`)
        .then((loaded) => {
          board = loaded
          showBoard()
          offerUnsaved()
        })
        .catch(() => (parts.summary.textContent = 'The highscore is offline right now'))

    const welcomeBack = (result) => {
      if (!result.has('highscore')) return
      const messages = {
        saved: `Saved: you are #${result.get('place')} on the board`,
        kept: `Your faster time stays on the board at #${result.get('place')}`,
        cancelled: 'Discord sign-in was cancelled; nothing was saved',
        expired: 'The sign-in took too long; win again to save a time',
      }
      const outcome = result.get('highscore')
      if (outcome === 'saved' || outcome === 'kept') dropUnsaved(game)
      parts.toast.textContent = messages[outcome] || 'The highscore could not be saved'
      parts.toast.hidden = false
      history.replaceState(null, '', window.location.pathname)
      if ((outcome === 'saved' || outcome === 'kept') && result.has('run')) {
        const stats = element('a', 'lab24-retry', 'My runs')
        stats.href = STATS_URL
        parts.toast.append(' · ', ...highscoreLinks(result.get('run'), result.get('place')), ' · ', stats)
        return
      }
      const signIn = remembered(signInKey(game))
      if (outcome === 'cancelled' && signIn !== null) {
        const again = element('a', 'lab24-retry', 'Sign in again')
        again.href = signIn
        parts.toast.append(' · ', again)
        return
      }
      setTimeout(() => (parts.toast.hidden = true), TOAST_MS)
    }

    const progressed = (event) => {
      const progress = event.detail
      const unlocking = progress.unlocked && !unlocked
      unlocked = progress.unlocked
      showEndless()
      if (progress.frames === 0) {
        parts.split.hidden = true
        parts.win.hidden = true
        run = null
        shown = null
        endlessPlayed = false
        version = progress.version
        offerUnsaved()
        return
      }
      if (progress.endless) {
        endlessPlayed = true
        showEndlessRun(progress)
        return
      }
      if (progress.won) {
        if (run !== null) return
        run = progress
        if (!endlessPlayed) keepUnsaved(game, progress)
        if (board !== null) showWin(progress, unlocking)
        else if (!endlessPlayed) parts.summary.textContent = `The highscore is offline right now. ${KEPT_ON_DEVICE}`
        return
      }
      if (board === null) return
      if (!endlessPlayed && progress.level > 0) showSplit(progress)
    }

    parts.save.addEventListener('click', save)
    parts.share.addEventListener('click', shareWin)
    parts.again.addEventListener('click', tryAgain)
    parts.discard.addEventListener('click', discard)
    window.addEventListener(PROGRESS_EVENT, progressed)
    const result = new URLSearchParams(window.location.hash.slice(1))
    winDialog(parts, result.get('highscore') === 'saved')
    welcomeBack(result)
    showEndless()
    if (window.matchMedia('(min-aspect-ratio: 8/5) and (min-width: 1000px)').matches) parts.details.open = true
    loadBoard()
  }

  const showAccount = (profile) => {
    const link = document.querySelector('[data-account]')
    if (link === null) return
    const shown = accountLink(profile, window.location.href)
    link.textContent = shown.text
    link.href = shown.href
    link.hidden = false
  }

  signedInPlayer().then((profile) => {
    showAccount(profile)
    identify(profile)
  })
  const root = document.querySelector('.lab24-race')
  if (root) race(root)
  const cards = document.querySelectorAll('[data-board]')
  if (cards.length > 0) {
    fillCards(cards, document.querySelectorAll('[data-plays]')).catch(() =>
      cards.forEach((card) => (card.textContent = 'The highscore is offline right now')),
    )
  }
})()
