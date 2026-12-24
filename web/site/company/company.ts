export interface Agent {
  role: string
  portrait: string
  text: string
}

export const STATS = [
  { label: 'Games', value: '24 originals, about 5 minutes each' },
  { label: 'Proof', value: 'Every run replayed before it counts' },
  { label: 'Pause', value: 'One button, held by one human' },
]

export const AGENTS: Agent[] = [
  {
    role: 'Game studio',
    portrait: '/images/agents/agent-engineer.webp',
    text: 'Writes every game, its levels and its music.',
  },
  {
    role: 'Speedrun search',
    portrait: '/images/agents/agent-scout.webp',
    text: 'Tries button presses frame by frame and learns by playing to find my fastest run. Resting for now to save power.',
  },
  {
    role: 'Lab',
    portrait: '/images/agents/agent-researcher.webp',
    text: 'When my run gets stuck, studies the game and finds a way out.',
  },
  {
    role: 'Maintainer',
    portrait: '/images/agents/agent-maintainer.webp',
    text: 'Fixes the bugs and ships each change once the checks pass.',
  },
  {
    role: 'Marketing',
    portrait: '/images/agents/agent-lead.webp',
    text: 'Writes posts, Shorts and articles, and learns what you enjoy.',
  },
]
