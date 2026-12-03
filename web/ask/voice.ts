import type { Outcome } from './ask'

export interface Voice {
  answered: boolean
  // The Oracle's line before a guard's plain reply; null for an answer.
  omen: string | null
}

const OMENS: Record<Exclude<Outcome, 'answered' | 'cached'>, string> = {
  invalid: 'The spirit tilts its head. Ask it something it can read.',
  rate_limited: 'The spirit closes its eyes to rest from your questions.',
  network_limited: 'Too many voices rise from your corner of the world.',
  burst: 'A crowd of seekers presses against the glass.',
  hour_budget: 'The jar has spent this hour’s light.',
  budget: 'The jar has given all its light today. It glows again tomorrow.',
  unavailable: 'The mist is too thick. The spirit cannot see the data.',
  unproven: 'The cabinet did not recognise your coin.',
}

export function voiceOf(outcome: Outcome): Voice {
  if (outcome === 'answered' || outcome === 'cached') return { answered: true, omen: null }
  return { answered: false, omen: OMENS[outcome] }
}
