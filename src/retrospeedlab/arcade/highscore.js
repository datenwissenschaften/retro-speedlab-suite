import { API, STATS_URL, accountLink, identify, signedInPlayer } from './account.js'
import {
  CHALLENGE_LINE,
  PLAY_PROMPT,
  RETRY_LINE,
  SAVE_LEVEL,
  SHARE_TEXT,
  abTest,
  challengeLine,
  playPrompt,
  retryLine,
  saveLevel,
  saveLevelLabel,
  savedLevel,
  sharedRun,
  shareText,
} from './challenge.js'
import { runSaved } from './arrival.js'
import { clock, gap, slower } from './clock.js'
import { tableRows } from './table.js'
import { dropUnsaved, keepUnsaved, unsavedRun } from './unsaved_run.js'
import { winDialog } from './win_dialog.js'

;(() => {
  const PROGRESS_EVENT = 'speedlab:progress'
  const RESTART_EVENT = 'speedlab:restart'
  const PAUSE_EVENT = 'speedlab:pause'
  const BOARDS_EVENT = 'lab24:boards'
  const TOP_PLACES = 10
  const REJECTED = 422
  const KEPT_ON_DEVICE = 'Your run is kept on this device; save it now or on your next visit'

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

  const target = (board, best, wording) => {
    const ai = aiEntry(board)
    if (best === null) return ai ? playPrompt(wording, ai.seconds) : 'Win it to set the first time'
    const ahead = board.entries.filter((entry) => entry.frames < best)
    if (ahead.length === 0) return `Your best ${clock(best / board.frame_rate)} beats the whole board`
    const next = ahead[ahead.length - 1]
    return `${gap(best / board.frame_rate, next.seconds)} s to beat #${next.place}`
  }

  const place = (board, frames) => 1 + board.entries.filter((entry) => entry.frames <= frames).length

  const fillCards = async (cards) => {
    const boards = await fetchJson('/highscores')
    const bySlug = Object.fromEntries(boards.map((board) => [board.game, board]))
    for (const card of cards) {
      card.textContent = card.dataset.board in bySlug ? summary(bySlug[card.dataset.board]) : ''
    }
    window.dispatchEvent(new CustomEvent(BOARDS_EVENT, { detail: boards }))
  }

  const listEntries = (list, board) => {
    list.replaceChildren(
      ...tableRows(board).map((shown) => {
        const row = element('li', `lab24-row lab24-${shown.kind}`, '')
        row.append(
          element('span', 'lab24-place', shown.place),
          element('span', 'lab24-name', shown.name),
          element('span', 'lab24-clock', shown.time),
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
    let challenger = null
    let prompt = null
    let prompted = false
    let promptStarted = false
    let started = false
    let playing = false
    let reached = 0
    let retry = null
    let retryShown = false
    let retried = false
    let asking = false
    let lost = null
    let saveTest = null
    let levelOffered = false
    let levelSaved = false
    let levelShown = false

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
      const best = storedBest(game, board.version)
      parts.summary.textContent = summary(board)
      parts.target.textContent =
        challenger === null
          ? target(board, best, prompt === null ? PLAY_PROMPT.choices[0] : prompt.variant)
          : challengeLine(challenger.test.variant, challenger.name, challenger.frames / board.frame_rate)
      listEntries(parts.entries, board)
      // only a first-timer without a challenge sees the play prompt, so only they count for its test
      if (prompted || prompt === null || challenger !== null || best !== null || !aiEntry(board)) return
      prompted = true
      prompt.view(parts.target)
    }

    const loadPrompt = async () => {
      prompt = await abTest(PLAY_PROMPT)
      if (board !== null) showBoard()
    }

    const loadChallenger = async (run) => {
      const [shared, test] = await Promise.all([fetchJson(`/ghosts/${game}/runs/${run}`), abTest(CHALLENGE_LINE)])
      challenger = { ...shared, test }
      test.view(parts.target)
      if (board !== null) showBoard()
    }

    const loadRetry = async () => {
      retry = await abTest(RETRY_LINE)
    }

    const loadSaveLevel = async () => {
      saveTest = await abTest(SAVE_LEVEL)
    }

    // a lost campaign run may put its level on the board; the first offer counts as the view
    const offerLevel = () => {
      if (lost === null || saveTest === null) return
      const run = lost
      const button = element('button', 'lab24-share', saveLevelLabel(saveTest.variant, reached))
      button.type = 'button'
      button.dataset.umamiEvent = 'Save level'
      button.dataset.umamiEventGame = game
      button.addEventListener('click', async () => {
        button.disabled = true
        const result = await saveLevel(game, run)
        parts.toast.textContent = result.text
        if (result.signIn !== null) {
          remember(signInKey(game), result.signIn)
          window.location.href = result.signIn
          return
        }
        if (!result.saved) return
        if (!levelSaved) saveTest.goal('saved')
        levelSaved = true
        loadBoard()
      })
      parts.toast.replaceChildren(button)
      parts.toast.hidden = false
      levelShown = true
      if (levelOffered) return
      levelOffered = true
      saveTest.view(button)
    }

    // a campaign run that ends without a win asks for another; only its first showing counts for the test
    // the title screen may reset the level, so the line names the level the run last reached
    const showRetry = () => {
      const wording = retry === null ? RETRY_LINE.choices[0] : retry.variant
      parts.split.hidden = false
      parts.split.className = 'lab24-split'
      parts.split.textContent = retryLine(wording, reached, board.ai_splits)
      asking = true
      offerLevel()
      if (retry === null || retryShown) return
      retryShown = true
      retry.view(parts.split)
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
        const versus = behind ? `+${gap(seconds, ai.seconds)} s behind me` : `Unlocked: you beat my time by ${gap(seconds, ai.seconds)} s`
        facts.push(fact(versus, behind ? 'lab24-behind' : 'lab24-ahead'))
      }
      if (challenger !== null) {
        const theirs = challenger.frames / board.frame_rate
        const behind = slower(seconds, theirs)
        const versus = behind ? `+${gap(seconds, theirs)} s behind ${challenger.name}` : `Unlocked: you beat ${challenger.name} by ${gap(seconds, theirs)} s`
        facts.push(fact(versus, behind ? 'lab24-behind' : 'lab24-ahead'))
        challenger.test.goal('won')
      }
      if (prompted) prompt.goal('won')
      if (retried) retry.goal('won')
      if (best === null || progress.frames < best) {
        const improvement = best === null ? 'Unlocked: your first win here' : `Unlocked: a new personal best, ${gap(best / board.frame_rate, seconds)} s faster`
        facts.push(fact(improvement, 'lab24-ahead'))
        storeBest(game, progress.version, progress.frames)
      } else {
        facts.push(fact(`+${gap(seconds, best / board.frame_rate)} s behind your best`, 'lab24-behind'))
      }
      if (unlocking) facts.push(fact('Unlocked: endless mode. Press Shift on the title', 'lab24-ahead'))
      openDialog(progress, facts, false)
      parts.status.hidden = !endlessPlayed
      parts.status.textContent = endlessPlayed ? 'This run played endless mode first, so it cannot be saved. Press R for a timed run from power-on.' : ''
      parts.save.hidden = endlessPlayed
      parts.save.disabled = endlessPlayed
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

    const shareRun = async (button, url, text) => {
      if (typeof navigator.share !== 'function') {
        await navigator.clipboard.writeText(`${text} ${url}`)
        button.textContent = 'Copied'
        return
      }
      try {
        await navigator.share({ title: document.title, text, url })
      } catch (error) {
        if (error.name !== 'AbortError') throw error
      }
    }

    // the text is ready before the click, since a share after a slow request loses the click's permission
    const shareButton = async (run, outcome) => {
      const [shared, daily, played, test] = await Promise.all([
        fetchJson(`/ghosts/${game}/runs/${run}`),
        fetchJson('/daily'),
        fetchJson(`/highscores/${game}`),
        abTest(SHARE_TEXT),
      ])
      const number = outcome === 'saved' && daily.board.game === game ? daily.number : null
      const ai = aiEntry(played)
      const text = shareText(test.variant, number, played.title, shared.frames / played.frame_rate, ai ? ai.seconds : null)
      const button = element('button', 'lab24-share', 'Share')
      button.type = 'button'
      button.dataset.umamiEvent = 'Share highscore'
      button.dataset.umamiEventGame = game
      button.addEventListener('click', async () => {
        test.goal('share')
        await shareRun(button, test.tag(`${API}/share/${game}/highscores/${run}`), text)
        setTimeout(() => (parts.toast.hidden = true), 8000)
      })
      test.view(button)
      return button
    }

    const loadBoard = () =>
      fetchJson(`/highscores/${game}`)
        .then((loaded) => {
          board = loaded
          showBoard()
          offerUnsaved()
        })
        .catch(() => (parts.summary.textContent = 'The highscore is offline right now'))

    // a level saved after the Discord sign-in counts as the save_level test's goal of this visit
    const levelBack = (result) => {
      const outcome = result.get('level')
      parts.toast.textContent = savedLevel(outcome, Number(result.get('reached')))
      parts.toast.hidden = false
      history.replaceState(null, '', window.location.pathname)
      if (outcome === 'saved') abTest(SAVE_LEVEL).then((test) => test.goal('saved'))
      setTimeout(() => (parts.toast.hidden = true), 8000)
    }

    const welcomeBack = (result) => {
      if (result.has('level')) return levelBack(result)
      if (!result.has('highscore')) return
      const messages = {
        saved: `Unlocked: #${result.get('place')} on the board. Your time is saved`,
        kept: `Your faster time stays on the board at #${result.get('place')}`,
        cancelled: 'Discord sign-in was cancelled; nothing was saved',
        expired: 'The sign-in took too long; win again to save a time',
      }
      const outcome = result.get('highscore')
      if (outcome === 'saved') runSaved()
      if (outcome === 'saved' || outcome === 'kept') dropUnsaved(game)
      parts.toast.textContent = messages[outcome] || 'The highscore could not be saved'
      parts.toast.hidden = false
      history.replaceState(null, '', window.location.pathname)
      if ((outcome === 'saved' || outcome === 'kept') && result.has('run')) {
        const stats = element('a', 'lab24-retry', 'Your runs')
        stats.href = STATS_URL
        parts.toast.append(' · ', stats)
        shareButton(result.get('run'), outcome).then((button) => stats.before(button, ' · '))
        return
      }
      const signIn = remembered(signInKey(game))
      if (outcome === 'cancelled' && signIn !== null) {
        const again = element('a', 'lab24-retry', 'Sign in again')
        again.href = signIn
        parts.toast.append(' · ', again)
        return
      }
      setTimeout(() => (parts.toast.hidden = true), 8000)
    }

    const progressed = (event) => {
      const progress = event.detail
      const unlocking = progress.unlocked && !unlocked
      const ended = playing && !progress.playing
      playing = progress.playing
      if (playing) reached = progress.level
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
      if (challenger !== null && !started) {
        started = true
        challenger.test.goal('play')
      }
      if (prompted && !promptStarted) {
        promptStarted = true
        prompt.goal('play')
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
      if (ended && run === null && !endlessPlayed) {
        lost = progress
        showRetry()
      }
      if (!progress.playing) return
      if (asking) {
        asking = false
        parts.split.hidden = true
      }
      if (levelShown) {
        levelShown = false
        parts.toast.hidden = true
      }
      if (retryShown && !retried) {
        retried = true
        retry.goal('play')
      }
      if (!endlessPlayed && progress.level > 0) showSplit(progress)
    }

    parts.save.addEventListener('click', save)
    parts.again.addEventListener('click', tryAgain)
    parts.discard.addEventListener('click', discard)
    parts.pause.addEventListener('click', () => window.dispatchEvent(new Event(PAUSE_EVENT)))
    window.addEventListener(PROGRESS_EVENT, progressed)
    const result = new URLSearchParams(window.location.hash.slice(1))
    winDialog(parts, result.get('highscore') === 'saved')
    welcomeBack(result)
    showEndless()
    if (window.matchMedia('(min-aspect-ratio: 8/5) and (min-width: 1000px)').matches) parts.details.open = true
    loadBoard()
    loadPrompt()
    loadRetry()
    loadSaveLevel()
    const vs = sharedRun(window.location.search)
    // a shared run that left the board is no challenge; the page races the board as usual
    if (vs !== null) loadChallenger(vs).catch(() => (challenger = null))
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
    fillCards(cards).catch(() =>
      cards.forEach((card) => (card.textContent = 'The highscore is offline right now')),
    )
  }
})()
