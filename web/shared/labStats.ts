import type { LabRunSummary } from './types'

const MINUTES_PER_HOUR = 60

export interface LabStats {
  runs: number
  shippedShare: number
  hours: number
  subagents: number
  turns: number
  minutesPerRun: number
  costPerRun: number
  costPerShipped: number | null
  toolErrorsPerRun: number
}

const sum = (runs: LabRunSummary[], pick: (run: LabRunSummary) => number) =>
  runs.reduce((total, run) => total + pick(run), 0)

export const labStats = (runs: LabRunSummary[]): LabStats => {
  const shipped = runs.filter((run) => run.outcome === 'deployed').length
  const cost = sum(runs, (run) => run.cost_usd)
  return {
    runs: runs.length,
    shippedShare: runs.length ? shipped / runs.length : 0,
    hours: sum(runs, (run) => run.minutes) / MINUTES_PER_HOUR,
    subagents: sum(runs, (run) => run.subagents),
    turns: sum(runs, (run) => run.turns),
    minutesPerRun: runs.length ? sum(runs, (run) => run.minutes) / runs.length : 0,
    costPerRun: runs.length ? cost / runs.length : 0,
    costPerShipped: shipped ? cost / shipped : null,
    toolErrorsPerRun: runs.length ? sum(runs, (run) => run.tool_errors) / runs.length : 0,
  }
}
