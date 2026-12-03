import { stampDate } from '@shared/time'
import type { LabRunSummary, Outcome, Progress } from '@shared/types'

export const OUTCOME_LABELS: Record<Outcome, string> = {
  deployed: 'Shipped code',
  notes: 'Notes only',
  rejected: 'Rejected',
}

const MINUTE_MS = 60_000
const REPORT_SLACK_MINUTES = 5

const reportTime = (name: string) => stampDate(name.replace(/\.md$/, '')).getTime()

export const reportOf = <Named extends { name: string }>(run: LabRunSummary, reports: Named[]) => {
  const start = stampDate(run.stamp).getTime()
  const opens = start - REPORT_SLACK_MINUTES * MINUTE_MS
  const closes = start + (run.minutes + REPORT_SLACK_MINUTES) * MINUTE_MS
  const during = reports.filter((report) => reportTime(report.name) >= opens && reportTime(report.name) <= closes)
  const distance = (report: Named) => Math.abs(reportTime(report.name) - start)
  return during.sort((left, right) => distance(left) - distance(right))[0] ?? null
}

export interface ProgressShare {
  share: number
  measured: number
}

export const progressShare = (runs: LabRunSummary[], outcome: Outcome): ProgressShare | null => {
  const measured = runs.filter((run) => run.outcome === outcome && run.progress !== null)
  if (!measured.length) return null
  const progressed = measured.filter((run) => run.progress?.progressed).length
  return { share: progressed / measured.length, measured: measured.length }
}

export const progressLine = (progress: Progress | null) => {
  if (progress === null) return 'What the search did next is measured once the next lab run starts.'
  if (!progress.progressed || progress.hours === null)
    return 'The search was still stuck when the next lab run started.'
  const later = `The search moved on ${progress.hours.toFixed(1)} h later`
  if (progress.seconds > 0) return `${later} and reached ${progress.seconds.toFixed(1)} s further.`
  if (progress.seconds < 0) return `${later} and ran ${(-progress.seconds).toFixed(1)} s faster.`
  return `${later}.`
}
