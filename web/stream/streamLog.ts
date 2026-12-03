import { eventLine } from './liveSearch'
import type { EngineEvent } from '@shared/types'
import type { Question } from './types'

const LOG_LINES = 5

export const mergedLog = (events: EngineEvent[], questions: Question[]) =>
  [
    ...events.map((event) => ({ at: event.at, kind: event.kind, text: eventLine(event) })),
    ...questions.map((item) => ({ at: item.at, kind: 'question', text: `${item.viewer} asked: ${item.question}` })),
  ]
    .sort((first, second) => second.at.localeCompare(first.at))
    .slice(0, LOG_LINES)
