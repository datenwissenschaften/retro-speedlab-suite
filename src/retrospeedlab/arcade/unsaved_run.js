const PREFIX = 'lab24.unsaved.'

const gamePrefix = (game) => `${PREFIX}${game}.`

const storedKeys = (game) =>
  Array.from({ length: localStorage.length }, (_, index) => localStorage.key(index)).filter((key) =>
    key.startsWith(gamePrefix(game)),
  )

export const keepUnsaved = (game, run) => {
  try {
    dropUnsaved(game)
    const { version, frames, inputs } = run
    localStorage.setItem(`${gamePrefix(game)}${version}`, JSON.stringify({ version, frames, inputs }))
  } catch {
    return
  }
}

export const unsavedRun = (game, version) => {
  try {
    const current = `${gamePrefix(game)}${version}`
    for (const key of storedKeys(game)) if (key !== current) localStorage.removeItem(key)
    const stored = localStorage.getItem(current)
    return stored === null ? null : JSON.parse(stored)
  } catch {
    return null
  }
}

export const dropUnsaved = (game) => {
  try {
    for (const key of storedKeys(game)) localStorage.removeItem(key)
  } catch {
    return
  }
}
