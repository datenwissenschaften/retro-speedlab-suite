const NEW_DAYS = 14
const DAY_MILLISECONDS = 86400000

export const isNew = (released, now) => now - Date.parse(released) < NEW_DAYS * DAY_MILLISECONDS
