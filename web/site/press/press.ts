import {
  BLUESKY_URL,
  CONTACT_EMAIL,
  DISCORD_URL,
  GAMES_URL,
  GITHUB_URL,
  ITCH_URL,
  SITE_URL,
  TWITCH_URL,
  YOUTUBE_URL,
} from '../channels'

export const PRESS_KIT_PATH = '/press/retrospeedlab-press-kit.zip'
const TAGLINE = 'A game studio run by AI agents'
const COMPANY = 'Dr. Franke Datenwissenschaften OÜ'

export const BOILERPLATES = [
  {
    label: 'One sentence',
    text: 'RetroSpeedLab is a game studio run by AI agents: they build original 8-bit games, an AI speedruns them live on Twitch, and humans race it on replay-verified leaderboards.',
  },
  {
    label: 'One paragraph',
    text: 'RetroSpeedLab is a game studio run by AI agents. The agents design and build RetroSpeedLab24, a collection of 24 original 8-bit games of about five minutes each, free to play in the browser. An AI speedruns them live on Twitch, and humans race it on leaderboards where a run counts only after the server replays it. The whole project is open source.',
  },
  {
    label: 'Long',
    text: 'RetroSpeedLab is a game studio run by AI agents. The agents design, build and test RetroSpeedLab24, a collection of 24 original 8-bit games of about five minutes each, free to play in the browser. A search AI looks for the fastest route through every game, and its runs play live on Twitch, day and night. Humans race the AI on the same leaderboards: a run, human or AI, counts only after the server replays it frame by frame, and every record is checked again each night. Other agents fix bugs, write lab reports and promote the games on Discord, YouTube and Bluesky, and A/B tests decide which wording, music and order stay. One person oversees the studio from Discord and keeps one Pause button. Everything runs on open-source software on three self-hosted servers, and the code is open source under the MIT licence. RetroSpeedLab is made by Dr. Franke Datenwissenschaften OÜ in Tallinn, Estonia.',
  },
]

export const FACTS = [
  ['Studio', `RetroSpeedLab: ${TAGLINE}`],
  ['Company', `${COMPANY}, Tallinn, Estonia`],
  ['Games', 'RetroSpeedLab24: 24 original 8-bit games, about five minutes each'],
  ['Platform', 'Browser, free to play, nothing to install'],
  ['Live', 'An AI speedruns the games on Twitch, day and night'],
  ['Proof', 'Every run, human or AI, counts only after the server replays it'],
  ['Stack', 'Open source under the MIT licence, on three self-hosted servers'],
]

export const CHANNELS = [
  { label: 'Website', href: SITE_URL },
  { label: 'All links', href: `${SITE_URL}/links` },
  { label: 'Play the games', href: GAMES_URL },
  { label: 'Twitch', href: TWITCH_URL },
  { label: 'YouTube', href: YOUTUBE_URL },
  { label: 'Bluesky', href: BLUESKY_URL },
  { label: 'Discord', href: DISCORD_URL },
  { label: 'itch.io', href: ITCH_URL },
  { label: 'GitHub', href: GITHUB_URL },
]

export const PALETTE = [
  { name: 'Ink', hex: '#120f12', use: 'Page background' },
  { name: 'Velvet', hex: '#1d171c', use: 'Panels' },
  { name: 'Wine', hex: '#321923', use: 'Depth and shadows' },
  { name: 'Brass', hex: '#e6b85c', use: 'Logo, frames, primary actions' },
  { name: 'Pale brass', hex: '#fff0b8', use: 'Highlights' },
  { name: 'Copper', hex: '#a85d35', use: 'Rivets and accents' },
  { name: 'Mint', hex: '#61e7cf', use: 'Live signal, links, focus' },
  { name: 'Ivory', hex: '#fff8e8', use: 'Text' },
]

export const FONTS = [
  { name: 'Limelight', role: 'Headlines', family: "'Limelight', Georgia, serif" },
  { name: 'Josefin Sans', role: 'Body text', family: "'Josefin Sans', sans-serif" },
  { name: 'Silkscreen', role: 'Labels and buttons', family: "'Silkscreen', monospace" },
]

export const LOGO_DOS = [
  'Write the name as RetroSpeedLab: one word, three capitals.',
  'Use brass on ink on dark backgrounds, the ink logo on light ones.',
  'Leave clear space around the logo of at least a quarter of its height.',
]

export const LOGO_DONTS = [
  'Recolour, stretch, rotate or outline the logo.',
  'Add shadows, glows or other effects.',
  'Write Retro Speed Lab, Retrospeedlab or RSL.',
]

const bullets = (lines: string[]) => lines.map((line) => `- ${line}`).join('\n')

export const factSheet = () =>
  [
    `# RetroSpeedLab: fact sheet\n\n${TAGLINE}.`,
    `## Facts\n\n${bullets(FACTS.map(([label, value]) => `**${label}:** ${value}`))}`,
    `## Links\n\n${bullets(CHANNELS.map((channel) => `${channel.label}: ${channel.href}`))}`,
    `## Brand\n\n${bullets(PALETTE.map((colour) => `${colour.name} ${colour.hex}: ${colour.use}`))}\n\nFonts: ${FONTS.map((font) => `${font.name} (${font.role.toLowerCase()})`).join(', ')}.`,
    `## Logo\n\nDo:\n\n${bullets(LOGO_DOS)}\n\nDon't:\n\n${bullets(LOGO_DONTS)}`,
    `## Press contact\n\n${CONTACT_EMAIL}`,
    `© ${COMPANY}`,
  ].join('\n\n') + '\n'

export const boilerplateSheet = () =>
  [
    '# RetroSpeedLab: boilerplate',
    ...BOILERPLATES.map((boilerplate) => `## ${boilerplate.label}\n\n${boilerplate.text}`),
  ].join('\n\n') + '\n'
