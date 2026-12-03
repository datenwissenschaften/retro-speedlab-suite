// Soft square-wave blips on a pentatonic scale, so any run of letters sounds like a voice, never a melody.
const PITCHES_HZ = [392, 440, 523.25, 587.33, 659.25]
const BLIP_SECONDS = 0.05
const VOLUME = 0.035
const SILENCE = 0.0001

export type Blip = (char: string) => void

// A blip per letter, made with WebAudio; the context starts on the visitor's click, as browsers require.
export function blipper(context: AudioContext): Blip {
  return (char) => {
    const start = context.currentTime
    const tone = context.createOscillator()
    const loudness = context.createGain()
    tone.type = 'square'
    tone.frequency.value = PITCHES_HZ[char.charCodeAt(0) % PITCHES_HZ.length]
    loudness.gain.setValueAtTime(VOLUME, start)
    loudness.gain.exponentialRampToValueAtTime(SILENCE, start + BLIP_SECONDS)
    tone.connect(loudness).connect(context.destination)
    tone.start(start)
    tone.stop(start + BLIP_SECONDS)
  }
}
