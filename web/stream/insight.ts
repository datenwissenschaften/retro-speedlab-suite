import { counted } from '@shared/naming'
import type { LabRunSummary } from '@shared/types'
import type { Critic } from './types'
import type { Milestone, Speedrun } from '@shared/types'

export interface InsightFact {
  label: string
  text: string
}

const DAY = new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', day: 'numeric', month: 'short' })

const OUTCOMES: Record<LabRunSummary['outcome'], string> = {
  deployed: 'shipped code',
  notes: 'added notes',
  rejected: 'was rejected',
}

const labText = (run: LabRunSummary) =>
  `The last lab run ${OUTCOMES[run.outcome]} after ${Math.round(run.minutes)} min and ${counted(run.subagents, 'subagent task')}`

const learnedText = (speedrun: Speedrun | null) => {
  const knowledge = speedrun?.knowledge
  if (!knowledge) return null
  const mechanic = knowledge.mechanics.at(-1)
  if (mechanic) return `${mechanic.title}: ${mechanic.text}`
  if (!knowledge.ram.length) return null
  const verified = knowledge.ram.filter((value) => value.verified).length
  return `${verified} of ${counted(knowledge.ram.length, 'RAM value')} verified`
}

const featText = (milestone: Milestone) => `${milestone.text} on ${DAY.format(new Date(milestone.at))}`

export const insightFacts = (
  speedrun: Speedrun | null,
  critic: Critic | null,
  labRuns: LabRunSummary[],
): InsightFact[] => {
  const feat = speedrun?.milestones?.at(-1)
  const lesson = critic?.lessons[0]
  const learned = learnedText(speedrun)
  return [
    ...(feat ? [{ label: 'Feat', text: featText(feat) }] : []),
    ...(labRuns.length ? [{ label: 'Lab', text: labText(labRuns[0]) }] : []),
    ...(learned ? [{ label: 'Learned', text: learned }] : []),
    ...(lesson ? [{ label: 'Lesson', text: lesson }] : []),
  ]
}
