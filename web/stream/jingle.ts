export const JINGLE = '/sounds/new-record.mp3'

type Player = Pick<HTMLAudioElement, 'paused' | 'currentTime' | 'play'>

// Two records in a row get one jingle: a jingle that still plays is never cut off and started again.
export const createJingle = (audio: Player, failed: (error: unknown) => void) => () => {
  if (!audio.paused) return
  audio.currentTime = 0
  audio.play().catch(failed)
}
