import type { SourceNumber } from '@shared/lake'
import type { LabStatus, LivePulse } from './types'

const LAB_STEPS: Record<LabStatus['kind'], string> = {
  started: 'Claude Code is working on the game',
  judging: 'The checks and the replay judge the change',
  finished: 'The lab run finished',
}

const HOMEPAGE_NUMBERS = ['twitch/followers', 'umami/visitors', 'github/commits_7d', 'discord/members']

export const gamePulse = (pulse: LivePulse | null, game: string) => ({
  search: pulse?.search.find((item) => item.game === game) ?? null,
  policy: pulse?.policy.find((item) => item.game === game) ?? null,
  lab: pulse?.lab?.game === game ? pulse.lab : null,
})

export const labStep = (lab: LabStatus) =>
  lab.kind === 'finished' && lab.outcome ? `${LAB_STEPS.finished}: ${lab.outcome}` : LAB_STEPS[lab.kind]

export const homepageNumbers = (numbers: SourceNumber[]) =>
  HOMEPAGE_NUMBERS.flatMap((key) => numbers.filter((number) => `${number.source}/${number.metric}` === key))
