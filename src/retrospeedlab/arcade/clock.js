export const hundredths = (seconds) => Math.floor(seconds * 100 + 1e-6)

export const clock = (seconds) => {
  const total = hundredths(seconds)
  const minutes = Math.floor(total / 6000)
  const rest = String(Math.floor((total % 6000) / 100)).padStart(2, '0')
  return `${minutes}:${rest}.${String(total % 100).padStart(2, '0')}`
}

export const gap = (first, second) => (Math.abs(hundredths(first) - hundredths(second)) / 100).toFixed(2)

export const slower = (first, second) => hundredths(first) > hundredths(second)
