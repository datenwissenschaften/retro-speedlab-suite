export const MUSIC_KEY = 'rsl-oracle-music'
// The loop is mastered at background loudness; this keeps it under the page's own sounds.
export const MUSIC_VOLUME = 0.3
const ON = 'on'
const OFF = 'off'

type Kept = Pick<Storage, 'getItem' | 'setItem'>

export function musicWanted(storage: Kept): boolean {
  return storage.getItem(MUSIC_KEY) === ON
}

export function rememberMusic(storage: Kept, on: boolean): void {
  storage.setItem(MUSIC_KEY, on ? ON : OFF)
}
