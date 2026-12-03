import { afterEach, describe, expect, test, vi } from 'vitest'
import { effectScope, nextTick, ref } from 'vue'
import { useFreshItem } from './freshItem'

const SHOW_MS = 1000

interface Said {
  at: string
  text: string
}

const said = (at: string, text: string): Said => ({ at, text })

const watching = () => {
  const polled = ref<{ items: Said[] } | null>(null)
  const scope = effectScope()
  const shown = scope.run(() => useFreshItem(polled, (item) => `${item.at}:${item.text}`, SHOW_MS))
  if (shown === undefined) throw new Error('The scope did not run')
  return { polled, shown, scope }
}

afterEach(() => {
  vi.useRealTimers()
})

describe('Feature: the stream shows what arrives while it runs', () => {
  test('Scenario: what was there before the overlay started stays off air', async () => {
    const { polled, shown } = watching()
    polled.value = { items: [said('1', 'old')] }
    await nextTick()
    expect(shown.value).toBeNull()
  })

  test('Scenario: a new item shows for a while and then goes', async () => {
    vi.useFakeTimers()
    const { polled, shown } = watching()
    polled.value = { items: [said('1', 'old')] }
    await nextTick()
    polled.value = { items: [said('1', 'old'), said('2', 'new')] }
    await nextTick()
    expect(shown.value).toEqual(said('2', 'new'))
    vi.advanceTimersByTime(SHOW_MS)
    expect(shown.value).toBeNull()
  })

  test('Scenario: the first item after an empty start shows', async () => {
    const { polled, shown } = watching()
    polled.value = { items: [] }
    await nextTick()
    polled.value = { items: [said('1', 'first')] }
    await nextTick()
    expect(shown.value).toEqual(said('1', 'first'))
  })

  test('Scenario: a failed poll does not bring an old item back', async () => {
    vi.useFakeTimers()
    const { polled, shown } = watching()
    polled.value = { items: [said('1', 'old')] }
    await nextTick()
    polled.value = null
    await nextTick()
    polled.value = { items: [said('1', 'old')] }
    await nextTick()
    expect(shown.value).toBeNull()
  })
})
