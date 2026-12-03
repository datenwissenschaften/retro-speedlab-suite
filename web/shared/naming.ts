const WORD_BOUNDARY = /([a-z])(?=[A-Z0-9])|([0-9])(?=[A-Za-z])|([A-Z])(?=[A-Z][a-z])/g

export const fmt = (value: number | null | undefined, digits: number) =>
  value == null ? '—' : Intl.NumberFormat('en', { maximumFractionDigits: digits }).format(value)

export const words = (name: string) => name.replace(WORD_BOUNDARY, '$1$2$3 ')

export const plural = (count: number, noun: string) => (count === 1 ? noun : `${noun}s`)

export const counted = (count: number, noun: string) => `${count} ${plural(count, noun)}`

const PERCENT = 100

export const countLabel = (count: number) => count.toLocaleString('en')

export const percentLabel = (share: number) => `${Math.round(share * PERCENT)}%`
