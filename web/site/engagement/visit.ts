const VISIT_KEY = 'rsl-visit'

const keptVisit = (): string => {
  const kept = sessionStorage.getItem(VISIT_KEY)
  if (kept !== null) return kept
  const visit = crypto.randomUUID()
  sessionStorage.setItem(VISIT_KEY, visit)
  return visit
}

const pageVisit = (error: unknown): string => {
  console.info('The visit id lasts only this page load', error)
  return crypto.randomUUID()
}

const tabVisit = (): string => {
  try {
    return keptVisit()
  } catch (error) {
    return pageVisit(error)
  }
}

export const VISIT = tabVisit()
