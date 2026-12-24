interface PageHead {
  title: string
  description: string
}

// the router sets these heads in the browser, the build writes them into each page's own HTML for crawlers
export const PAGE_HEADS = {
  '/how-it-works': {
    title: 'How the AI speedruns',
    description:
      'Meet my crew of AI agents: they build my 8-bit games, hunt for my fastest runs and replay every run before it counts.',
  },
  '/progress': {
    title: 'The run',
    description: 'My speedrun of every RetroSpeedLab24 game from power-on: record times and the splits to beat.',
  },
  '/boards': {
    title: 'Humans vs the AI',
    description:
      'Win a RetroSpeedLab24 game in your browser and your time goes on its board, right next to mine. Can you beat the AI?',
  },
  '/press': {
    title: 'Press kit',
    description: 'RetroSpeedLab press kit: facts, live numbers, boilerplate texts, logos, media and one ZIP download.',
  },
  '/links': {
    title: 'Links',
    description: 'Play my games, watch me live on Twitch, join the Discord: every RetroSpeedLab channel in one place.',
  },
} satisfies Record<string, PageHead>
