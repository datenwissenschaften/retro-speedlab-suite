import { describe, expect, it } from 'vitest'
import { warpAt } from './warp'

describe('The warp that brings the cabinet over the page', () => {
  it('tears the cabinet in hard and settles it still and whole', () => {
    const start = warpAt(0, 'in', false)
    const middle = warpAt(0.5, 'in', false)
    const end = warpAt(1, 'in', false)
    expect(start.scale).toBeGreaterThan(middle.scale)
    expect(middle.scale).toBeGreaterThan(end.scale)
    expect(end).toEqual({ scale: 0, frequency: expect.any(Number), opacity: 1 })
    expect(start.opacity).toBe(0)
  })

  it('tears the cabinet away when it closes', () => {
    expect(warpAt(0, 'out', false)).toEqual(warpAt(1, 'in', false))
    expect(warpAt(1, 'out', false)).toEqual(warpAt(0, 'in', false))
  })

  it('only fades for visitors who ask for less motion', () => {
    expect(warpAt(0, 'in', true).scale).toBe(0)
    expect(warpAt(0.5, 'in', true).scale).toBe(0)
    expect(warpAt(1, 'in', true).opacity).toBe(1)
  })

  it('holds still outside the animation', () => {
    expect(warpAt(-1, 'in', false)).toEqual(warpAt(0, 'in', false))
    expect(warpAt(2, 'in', false)).toEqual(warpAt(1, 'in', false))
  })
})
