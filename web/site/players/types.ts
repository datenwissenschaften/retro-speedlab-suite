interface PersonalBest {
  game: string
  title: string
  version: string
  frames: number
  seconds: number
  place: number
  run: string
}

export interface PlayerChoices {
  show_name: boolean
  analytics: boolean
}

export interface PlayerProfile extends PlayerChoices {
  id: number
  name: string
  board_name: string
  avatar_url: string | null
  analytics_id: string | null
  since: string
  bests: PersonalBest[]
  theme_to_pick: string | null
}
