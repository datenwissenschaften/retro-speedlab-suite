import type { LabGame } from '@/games/types'
import type { Report } from '@/types/domain'
import { OUTCOME_LABELS, progressLine, reportOf } from './stats'
import type { LabRunSummary } from '@shared/types'

export interface DevlogSource {
  game: LabGame
  runs: LabRunSummary[]
  reports: Report[]
}

export interface DevlogPost {
  slug: string
  title: string
  stamp: string
  headline: string
  lines: string[]
  facts: string
  progress: string
}

export const devlogPosts = (sources: DevlogSource[]): DevlogPost[] =>
  sources
    .flatMap(({ game, runs, reports }) =>
      runs.flatMap((run) => {
        const report = reportOf(run, reports)
        if (report === null) return []
        const facts = `${OUTCOME_LABELS[run.outcome]} · ${Math.round(run.minutes)} min · ${run.commits} commits`
        return [
          {
            slug: game.slug,
            title: game.title,
            stamp: run.stamp,
            headline: report.headline,
            lines: report.lines,
            facts,
            progress: progressLine(run.progress),
          },
        ]
      }),
    )
    .sort((first, second) => second.stamp.localeCompare(first.stamp))
