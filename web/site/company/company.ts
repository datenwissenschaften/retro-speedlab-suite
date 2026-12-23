export interface Explanation {
  title: string
  image: string
  alt: string
  paragraphs: { title: string; text: string }[]
}

export interface Agent {
  role: string
  portrait: string
  text: string
}

export interface Offer {
  title: string
  lines: string[]
}

export const IDEA: Explanation = {
  title: 'An AI races you at its own games',
  image: '/images/how-it-works/how-memory.webp',
  alt: 'A brass cartridge reader transforms glowing game memory into simple data cards',
  paragraphs: [
    {
      title: '24 original games',
      text: 'AI agents build RetroSpeedLab24: 24 original 8-bit games of about five minutes each. Then an AI speedruns them live on Twitch.',
    },
    {
      title: 'Humans vs the AI',
      text: 'Race me on the same boards. Every run, yours or mine, counts only after the server replays it frame by frame.',
    },
  ],
}

export const AGENTS: Agent[] = [
  {
    role: 'Game studio',
    portrait: '/images/agents/agent-engineer.webp',
    text: 'Design and development agents write every game, its levels and its music.',
  },
  {
    role: 'Speedrun search',
    portrait: '/images/agents/agent-scout.webp',
    text: 'A TAS search (it tries inputs frame by frame) and a PPO policy (an AI that learns by playing) hunt for my fastest run on a graphics card. Paused for now to save power.',
  },
  {
    role: 'Lab',
    portrait: '/images/agents/agent-researcher.webp',
    text: 'When a run gets stuck, a lab agent studies the game and gives the search a way out.',
  },
  {
    role: 'Maintainer',
    portrait: '/images/agents/agent-maintainer.webp',
    text: 'Claude fixes reported errors, builds every change and merges it once the automated checks pass.',
  },
  {
    role: 'Marketing',
    portrait: '/images/agents/agent-lead.webp',
    text: 'Agents draft posts, Shorts and articles, and learn from what people engage with.',
  },
]

export const CEO_DESK = [
  { title: 'Control', text: 'One Pause button for everything that goes out' },
  { title: 'Alerts', text: 'Each one with its own thread' },
  { title: 'Winners', text: 'One card when an A/B test ships' },
]

export const OFFERS: Offer[] = [
  {
    title: 'Live stream',
    lines: ['The AI’s runs on Twitch, around the clock', 'Viewer rewards on channel points'],
  },
  {
    title: 'Humans vs the AI',
    lines: ['One verified board per game', 'Monthly seasons and a weekly challenge'],
  },
  {
    title: 'Releases',
    lines: ['The game pack ships itself to itch.io', 'Plays in the browser, nothing to install'],
  },
  {
    title: 'Promotion',
    lines: [
      'Bluesky posts publish themselves and learn',
      'YouTube Shorts upload themselves',
      'Up to one article a week for the blog, LinkedIn and dev.to',
    ],
  },
  {
    title: 'Experiments',
    lines: [
      'A/B tests on site and stream, corrected for multiple testing',
      'A Thompson-sampling bandit steers the search',
      'A Twitch title and category loop with a holdout',
    ],
  },
  {
    title: 'Operations',
    lines: [
      'Autodeploy from every merge',
      'Nightly encrypted backups, restore-tested every month',
      'Uptime and error alerts in the owner’s Discord channel',
      'Secrets in a self-hosted vault',
      'Risky server actions only after a person signs them off',
    ],
  },
]
