export type Arm = 'fixed' | 'adaptive' | 'holdout'

export interface RankedItem {
  item: string
  share: number
}

export interface Ranking {
  mode: Arm
  reason: string
  items: readonly RankedItem[]
}

export const fixedRanking = (reason: string): Ranking => ({ mode: 'fixed', reason, items: [] })

export const servedOrder = (ranking: Ranking): string[] =>
  ranking.mode === 'fixed' ? [] : ranking.items.map((ranked) => ranked.item)

export const mergeOrder = <T>(fixed: readonly T[], served: readonly string[], key: (item: T) => string): T[] => {
  const known = new Map(fixed.map((item) => [key(item), item]))
  const first = [...new Set(served)].flatMap((name) => {
    const item = known.get(name)
    return item === undefined ? [] : [item]
  })
  const placed = new Set(first.map(key))
  return [...first, ...fixed.filter((item) => !placed.has(key(item)))]
}

export const rankedOrder = (ranking: Ranking, fixed: readonly string[]) =>
  mergeOrder(fixed, servedOrder(ranking), (item) => item)
