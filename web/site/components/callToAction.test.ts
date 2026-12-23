import { describe, expect, it } from 'vitest'
import { GAMES_URL, TWITCH_URL } from '@/channels'
import { callToAction } from './callToAction'

describe("The navigation's call to action", () => {
  it('sends "Beat me" to the games', () => {
    expect(callToAction('beat_the_ai')).toMatchObject({ label: 'Beat me', href: GAMES_URL, event: 'games-click' })
  })

  it('sends "Watch me live" to the stream', () => {
    expect(callToAction('watch_live')).toMatchObject({
      label: 'Watch me live',
      href: TWITCH_URL,
      event: 'twitch-click',
    })
  })
})
