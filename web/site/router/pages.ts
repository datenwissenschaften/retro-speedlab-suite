interface PageHead {
  title: string
  description: string | null
}

// the router sets these heads in the browser, the build writes them into each page's own HTML for crawlers
export const PAGE_HEADS = {
  '/how-it-works': { title: 'How the AI speedruns', description: null },
  '/progress': { title: 'The run', description: null },
  '/boards': { title: 'Humans vs the AI', description: null },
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
