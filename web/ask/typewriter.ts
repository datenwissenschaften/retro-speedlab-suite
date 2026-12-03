// The Oracle speaks a little slower than it could read, and breathes at commas and full stops.
export const CHAR_MS = 26
export const COMMA_MS = 110
export const STOP_MS = 260
const COMMA = /[,;:]/
const STOP = /[.!?\n]/
const SPOKEN = /[\p{L}\p{N}]/u

const pauseAfter = (char: string): number => {
  if (STOP.test(char)) return STOP_MS
  if (COMMA.test(char)) return COMMA_MS
  return 0
}

export function revealTimes(text: string): number[] {
  const times: number[] = []
  let at = 0
  for (const char of text) {
    at += CHAR_MS
    times.push(at)
    at += pauseAfter(char)
  }
  return times
}

export function revealedAt(times: number[], elapsedMs: number): number {
  const next = times.findIndex((at) => at > elapsedMs)
  return next === -1 ? times.length : next
}

// Which characters make a sound: every other letter or digit, so the voice stays soft.
export function blips(text: string): boolean[] {
  let spoken = 0
  return [...text].map((char) => SPOKEN.test(char) && spoken++ % 2 === 0)
}
