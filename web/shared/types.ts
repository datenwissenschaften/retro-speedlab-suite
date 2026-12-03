interface MovieSegment {
  state: string
  reached: string
  start_frame: number
  frames: number
}

export interface Movie {
  version: string
  frames: number
  seconds: number
  frame_rate: number
  segments: MovieSegment[]
  part: string
  video?: string | null
}

export interface Split {
  level: string
  seconds: number
  level_seconds: number
  first_seconds?: number | null
}

interface Level {
  name: string
  states: string[]
}

export interface Stuck {
  state: string
  since: string
  searches: number
}

export interface SearchWorker {
  seed: number
  role?: string | null
  mode?: string | null
  cells: number
  frames: number
  best_frames: number | null
}

export interface Search {
  state: string
  round: number
  rounds: number
  beat: number | null
  started_at: string
  ends_at: string
  workers: SearchWorker[]
  cells: number
  frames: number
  frames_per_second: number
  best_frames: number | null
  closest?: number | null
}

export interface EngineEvent {
  at: string
  kind: 'found' | 'checkpoint' | 'improved' | 'stuck' | 'lab'
  state: string
  frames: number | null
}

export interface Compare {
  version: string
  state: string
  before_frames: number
  after_frames: number
  at: string
}
export interface Game {
  id: string
  title: string
  collection: string
  category?: string | null
}

interface Timing {
  power_on_seconds: number
  start_seconds: number
  start_frame: number
}

export interface Speedrun {
  game?: Game | null
  frames: number
  seconds: number
  frame_rate: number
  segments: { state: string; frames: number }[]
  splits: Split[]
  levels: Level[]
  opening?: string | null
  timing?: Timing | null
  reached: string
  won: boolean
  searching: string
  stuck: Stuck | null
  updated_at: string
  goals?: Record<string, string> | null
  search?: Search | null
  events?: EngineEvent[] | null
  history?: { at: string; seconds: number }[] | null
  objectives?: Objective[] | null
  milestones?: Milestone[] | null
  movie?: Movie | null
  compare?: Compare | null
  practice?: Record<string, LevelPractice> | null
  reel?: Movie[] | null
  closest?: Record<string, number> | null
  knowledge?: Knowledge | null
  sprites?: Sprite[] | null
}

export interface LevelPractice {
  reached: string
  pieces: number
  frames: number
  seconds: number
  beaten: boolean
  loaded: boolean
  details: Record<string, number>
}

export interface Objective {
  level: 'game' | 'level' | 'state'
  text: string
}

export interface Milestone {
  at: string
  kind: string
  text: string
}
interface Mechanic {
  title: string
  text: string
}

interface Player {
  name: string
  text: string
  sprite: string | null
}

interface Enemy {
  name: string
  text: string
  sprite: string | null
  levels: (string | number)[]
}

interface Powerup {
  name: string
  text: string
  sprite: string | null
  effect: string
}

export interface LevelGoal {
  name: string
  goal: string
  route: string
  hazards: string[]
}

export interface RamValue {
  address: string | number
  name: string
  meaning: string
  verified: boolean
}

export interface Knowledge {
  mechanics: Mechanic[]
  player: Player | null
  enemies: Enemy[]
  powerups: Powerup[]
  levels: LevelGoal[]
  ram: RamValue[]
}
export interface Sprite {
  signature: string
  name: string
  png: string
}

export interface GameSpeedrun extends Speedrun {
  run_video: string | null
  movie_video: string | null
}

export type Outcome = 'deployed' | 'notes' | 'rejected'

export interface LabRunSummary {
  game: string
  stamp: string
  outcome: Outcome
  cost_usd: number
  minutes: number
  turns: number
  subagents: number
  commits: number
  tool_errors: number
  progress: Progress | null
}

export interface Progress {
  progressed: boolean
  hours: number | null
  seconds: number
}
