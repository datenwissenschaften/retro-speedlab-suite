import type { LabRunSummary } from '@shared/types'

export interface TimelineBlock {
  lane: number
  start: number
  end: number
  name: string
  failed: boolean
}

interface Handoff {
  at: number
  source: number
  target: number
}

export interface Timeline {
  lanes: string[]
  blocks: TimelineBlock[]
  handoffs: Handoff[]
}

export interface LabRun extends LabRunSummary {
  timeline: Timeline
}

export interface LabInsight {
  runs: number
  lines: string[]
}
