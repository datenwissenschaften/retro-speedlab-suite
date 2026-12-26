import type { Outcome } from './ask'

export interface Voice {
  answered: boolean
  // The Oracle's line before a guard's plain reply; null for an answer.
  omen: string | null
}

const OMENS: Record<Exclude<Outcome, 'answered' | 'cached'>, string> = {
  invalid: 'I tilt my head. Ask me something I can read.',
  rate_limited: 'Phew, so many questions! Let me cool my gears.',
  network_limited: 'Your corner of the world asks a lot today.',
  burst: 'A crowd is pressing against my glass.',
  hour_budget: 'My jar has spent this hour’s steam.',
  budget: 'My jar is out of steam for today. I glow again tomorrow.',
  unavailable: 'The steam is too thick. I cannot see my records.',
  unproven: 'My cabinet did not take your coin.',
}

export function voiceOf(outcome: Outcome): Voice {
  if (outcome === 'answered' || outcome === 'cached') return { answered: true, omen: null }
  return { answered: false, omen: OMENS[outcome] }
}
