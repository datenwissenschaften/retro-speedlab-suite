const NEW_DAYS = 14
const DAY_MS = 86_400_000

export const isNew = (released: string, now: Date) => now.getTime() - Date.parse(released) < NEW_DAYS * DAY_MS
