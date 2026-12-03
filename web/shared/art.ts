const PORTRAITS = new Set(['lead', 'scout', 'researcher', 'engineer', 'verifier', 'critic', 'maintainer'])
const NUMBERED = / \d+$/

export const portrait = (name: string) => {
  const role = name.replace(NUMBERED, '').toLowerCase()
  return PORTRAITS.has(role) ? `/images/agents/agent-${role}.webp` : null
}
