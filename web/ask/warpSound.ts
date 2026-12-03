import { WARP_MS, type Direction } from './warp'

const SECONDS = WARP_MS / 1000
// A noise band sweeping through a detuned, wobbling drone, all through a hard clipper: a tape tearing open.
const SWEEP_HZ: Record<Direction, [number, number]> = { in: [180, 2600], out: [2600, 180] }
const DRONE_HZ: Record<Direction, [number, number]> = { in: [55, 110], out: [110, 41] }
const DETUNE_CENTS = 14
const WOBBLE_HZ = 9
const WOBBLE_DEPTH_HZ = 18
const BAND_Q = 7
const DRIVE = 18
const PEAK = 0.08
const PEAK_AT = 0.35
const SILENCE = 0.0001
const CURVE_POINTS = 1024

function clipper(context: AudioContext): WaveShaperNode {
  const curve = new Float32Array(CURVE_POINTS)
  for (let index = 0; index < CURVE_POINTS; index++) {
    curve[index] = Math.tanh(DRIVE * ((index / (CURVE_POINTS - 1)) * 2 - 1))
  }
  const shaper = context.createWaveShaper()
  shaper.curve = curve
  return shaper
}

function noise(context: AudioContext): AudioBufferSourceNode {
  const buffer = context.createBuffer(1, Math.ceil(context.sampleRate * SECONDS), context.sampleRate)
  const samples = buffer.getChannelData(0)
  for (let index = 0; index < samples.length; index++) samples[index] = Math.random() * 2 - 1
  const source = context.createBufferSource()
  source.buffer = buffer
  return source
}

function drone(context: AudioContext, direction: Direction, detune: number): OscillatorNode {
  const [from, to] = DRONE_HZ[direction]
  const start = context.currentTime
  const tone = context.createOscillator()
  tone.type = 'sawtooth'
  tone.detune.value = detune
  tone.frequency.setValueAtTime(from, start)
  tone.frequency.exponentialRampToValueAtTime(to, start + SECONDS)
  return tone
}

// The sound of the warp; the context must have started on the visitor's click, as browsers require.
export function warpSound(context: AudioContext, direction: Direction): void {
  const start = context.currentTime
  const end = start + SECONDS
  const [from, to] = SWEEP_HZ[direction]
  const hiss = noise(context)
  const band = context.createBiquadFilter()
  band.type = 'bandpass'
  band.Q.value = BAND_Q
  band.frequency.setValueAtTime(from, start)
  band.frequency.exponentialRampToValueAtTime(to, end)
  const low = drone(context, direction, -DETUNE_CENTS)
  const high = drone(context, direction, DETUNE_CENTS)
  const wobble = context.createOscillator()
  const depth = context.createGain()
  wobble.frequency.value = WOBBLE_HZ
  depth.gain.value = WOBBLE_DEPTH_HZ
  wobble.connect(depth)
  depth.connect(low.frequency)
  depth.connect(high.frequency)
  const loudness = context.createGain()
  loudness.gain.setValueAtTime(SILENCE, start)
  loudness.gain.exponentialRampToValueAtTime(PEAK, start + SECONDS * PEAK_AT)
  loudness.gain.exponentialRampToValueAtTime(SILENCE, end)
  const shaper = clipper(context)
  hiss.connect(band).connect(shaper)
  low.connect(shaper)
  high.connect(shaper)
  shaper.connect(loudness).connect(context.destination)
  for (const source of [hiss, low, high, wobble]) {
    source.start(start)
    source.stop(end)
  }
}
