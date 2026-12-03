interface TwitchPlayerOptions {
  channel: string
  parent: string[]
  width: string
  height: string
  muted: boolean
  autoplay: boolean
}

export interface TwitchPlayer {
  addEventListener(event: string, callback: () => void): void
  pause(): void
}

export interface TwitchPlayerConstructor {
  new (element: HTMLElement, options: TwitchPlayerOptions): TwitchPlayer
  readonly PLAYING: string
  readonly PAUSE: string
  readonly ENDED: string
  readonly OFFLINE: string
}

declare global {
  interface Window {
    Twitch?: { Player: TwitchPlayerConstructor }
  }
}
