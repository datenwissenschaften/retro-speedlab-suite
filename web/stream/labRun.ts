import { minutesLeft } from '@shared/runtime'
import type { LabAction, LabRun } from './types'

export const ACCEPTED = 'claude'

const ACTIONS: Record<string, { line: string; verb: string }> = {
  thinking: { line: 'Thinking it through', verb: 'Thinking about' },
  reading: { line: 'Reading the code', verb: 'Reading' },
  searching: { line: 'Looking through the code', verb: 'Looking through' },
  editing: { line: 'Editing the code', verb: 'Editing' },
  running: { line: 'Running a check', verb: 'Running' },
  researching: { line: 'Researching the game', verb: 'Researching' },
}
const WORKING = { line: 'Working', verb: 'Working on' }

export const actionLine = (action: LabAction | undefined) => {
  if (!action) return 'Getting started'
  const { line, verb } = ACTIONS[action.kind] ?? WORKING
  return action.file ? `${verb} ${action.file}` : line
}

export const accepted = (lab: LabRun) => lab.phase === 'decided' && lab.duel?.winner === ACCEPTED

export const labClock = (lab: LabRun, now: Date) => {
  if (lab.phase === 'working') return `Lab run · ${minutesLeft(lab.work_until, now)} min left`
  if (lab.phase === 'judging') return 'Checking the change: tests, replay'
  return 'Lab run'
}

export const phaseTag = (lab: LabRun) => {
  if (lab.phase === 'working') return 'Working'
  if (lab.phase === 'judging') return 'Testing'
  return accepted(lab) ? 'Shipped' : 'Not shipped'
}
