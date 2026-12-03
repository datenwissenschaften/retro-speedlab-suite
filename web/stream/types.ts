import type { Compare, Speedrun } from '@shared/types'

export interface MovieMemory {
  version: string
  every: number
  keys: string[]
  samples: (number | null)[][]
}
export interface CodeHunk {
  file: string
  lines: string[]
  commit: string
}

interface LabAgent {
  actions: LabAction[]
  changes: LabChanges | null
  code?: CodeHunk | null
}

export interface Commentary {
  lines: CommentaryLine[]
}

interface CommentaryLine {
  at: string
  kind: 'start' | 'segment' | 'faster' | 'level' | 'stuck' | 'lab_started' | 'lab_finished' | 'won' | 'update'
  text: string
}

export interface LabAction {
  kind: string
  file: string | null
}

interface LabChanges {
  commits: number
  subjects: string[]
  files: number
  added: number
  removed: number
}

interface LabVerdict {
  winner: 'claude' | 'none'
  confidence: number
  scores: never[]
}

export interface TeamMember {
  name: string
  role: string
  state: 'waiting' | 'working' | 'done'
  step: string | null
  since: string
}

export interface Handoff {
  at: string
  from: string
  to: string
  task: string
}

export interface LabRun {
  active: true
  until: string
  work_until: string
  phase: 'working' | 'judging' | 'decided'
  agents: Record<string, LabAgent>
  duel: LabVerdict | null
  team?: TeamMember[] | null
  handoffs?: Handoff[] | null
}

export interface Critic {
  at: string
  runs: number
  lessons: string[]
}

export interface Question {
  at: string
  viewer: string
  question: string
  answer: string
}

export interface Questions {
  items: Question[]
}

interface OracleAnswer {
  at: string
  question: string
  answer: string
}

export interface OracleAnswers {
  items: OracleAnswer[]
}

interface NamedWorker {
  name: string
  viewer: string
  until: string
}

interface Pick {
  game: string
  title: string
  version: string
  viewer: string
  until: string
}

export interface Rain {
  id: string
  at: string
  viewer: string
  emotes: string[]
}

export interface Perks {
  workers: NamedWorker[]
  pick: Pick | null
  rains: Rain[]
}

export interface Snapshot {
  server?: { release: string; twitch: boolean }
  metadata?: {
    lab_run?: LabRun | { active: false; until: null; work_until: null }
    speedrun?: Speedrun
    critic?: Critic | null
    pick?: Pick
  }
}

export interface StreamEvent {
  name: string
  amount: number
}

export interface StreamEvents {
  follower: string | null
  subscriber: string | null
  raid: StreamEvent | null
  cheer: StreamEvent | null
  followers: number
  subscribers: number
}

export interface CompareClip {
  compare: Compare
  source: string
}
