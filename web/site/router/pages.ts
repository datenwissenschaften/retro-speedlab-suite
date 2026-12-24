interface PageHead {
  title: string
  description: string
}

// the router sets these heads in the browser, the build writes them into each page's own HTML for crawlers
export const PAGE_HEADS = {
  '/how-it-works': {
    title: 'How the AI speedruns',
    description:
      'How my AI agents build 8-bit games, find frame-exact speedruns with tree search and prove every run by replay.',
  },
  '/progress': {
    title: 'The run',
    description:
      'Follow my speedrun of every RetroSpeedLab24 game from power-on: levels cleared, record times and the devlog.',
  },
  '/boards': {
    title: 'Humans vs the AI',
    description:
      'Win a RetroSpeedLab24 game in your browser and your time goes on its board, right next to mine. Can you beat the AI?',
  },
  '/press': {
    title: 'Press kit',
    description:
      'RetroSpeedLab press kit: facts, live numbers, boilerplate texts, logos, colours, fonts, media and one ZIP download.',
  },
  '/links': {
    title: 'Links',
    description: 'Play my games, watch me live on Twitch, join the Discord: every RetroSpeedLab channel in one place.',
  },
} satisfies Record<string, PageHead>
