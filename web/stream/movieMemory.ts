import type { MovieMemory } from './types'

export const memoryAt = (memory: MovieMemory, frameRate: number, seconds: number): Record<string, number> => {
  if (!memory.samples.length) return {}
  const sample = Math.min(Math.floor((seconds * frameRate) / memory.every), memory.samples.length - 1)
  const values = memory.samples[Math.max(0, sample)]
  return Object.fromEntries(memory.keys.flatMap((key, index) => (values[index] === null ? [] : [[key, values[index]]])))
}
