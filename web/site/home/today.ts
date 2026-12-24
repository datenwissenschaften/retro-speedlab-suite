import type { Board, Challenge, Daily, RaceHour } from '@shared/highscores'
import { stopwatch } from '@shared/runtime'
import { playUrl } from '@/games/games'

export interface TodayItem {
  key: 'daily' | 'challenge' | 'race_hour'
  game: string
  label: string
  title: string
  line: string
  href: string
}

const myTime = (board: Board) => {
  const mine = board.entries.find((entry) => entry.ai)
  return mine === undefined ? 'No time from me yet' : `My time: ${stopwatch(mine.seconds)}`
}

const raceTime = (race: RaceHour, zone: string) =>
  new Intl.DateTimeFormat('en', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
    timeZone: zone,
    timeZoneName: 'short',
  }).formatRange(new Date(race.starts), new Date(race.ends))

const dailyItem = (daily: Daily): TodayItem => ({
  key: 'daily',
  game: daily.board.game,
  label: `Daily #${daily.number}`,
  title: daily.board.title,
  line: myTime(daily.board),
  href: playUrl(daily.board.game),
})

const challengeItem = (challenge: Challenge): TodayItem => ({
  key: 'challenge',
  game: challenge.board.game,
  label: 'Weekly challenge',
  title: challenge.board.title,
  line: myTime(challenge.board),
  href: playUrl(challenge.board.game),
})

const raceItem = (race: RaceHour, zone: string): TodayItem => ({
  key: 'race_hour',
  game: race.board.game,
  label: 'Race hour',
  title: race.board.title,
  line: raceTime(race, zone),
  href: playUrl(race.board.game),
})

export const todayItems = (daily: Daily | null, challenge: Challenge | null, race: RaceHour | null, zone: string) =>
  [
    daily === null ? null : dailyItem(daily),
    challenge === null ? null : challengeItem(challenge),
    race === null ? null : raceItem(race, zone),
  ].filter((item): item is TodayItem => item !== null)
