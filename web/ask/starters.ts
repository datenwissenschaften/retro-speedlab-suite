import axios, { type AxiosInstance } from 'axios'

// Each open shows three starters: today's daily, my record in another game, and one of these.
export const POOL = [
  'How do I beat you?',
  'Which of your games is the hardest?',
  'Which game should I play first?',
  "What's your fastest run?",
  'Can a human still beat you?',
  'How do I build a bot that races you?',
  'What do you do in the lab at night?',
  'Which record did you break last?',
  'Where are you still slow?',
  'Which game gives you the most trouble?',
  'How do you get faster every day?',
  'What should I practise to catch you?',
]

// The ask app's GET /api/starters: today's daily on the website and the titles of all my games.
export interface Starters {
  daily: string
  titles: string[]
}

type Random = () => number

// While my games are unknown, the pool fills all three.
const SHOWN = 3

function drawn(items: string[], count: number, random: Random): string[] {
  const left = [...items]
  return Array.from({ length: count }, () => left.splice(Math.floor(random() * left.length), 1)[0])
}

export function startersOf(found: Starters | null, random: Random): string[] {
  if (found === null) return drawn(POOL, SHOWN, random)
  const [rival] = drawn(
    found.titles.filter((title) => title !== found.daily),
    1,
    random,
  )
  return [
    `How do I beat you in ${found.daily}, today's daily?`,
    `What's your record in ${rival}?`,
    ...drawn(POOL, 1, random),
  ]
}

export async function loadStarters(client: AxiosInstance): Promise<Starters | null> {
  try {
    return (await client.get<Starters>('/starters')).data
  } catch (error) {
    if (!axios.isAxiosError(error)) throw error
    return null
  }
}
