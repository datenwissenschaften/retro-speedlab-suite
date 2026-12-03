import type { Handoff, LabRun, TeamMember } from './types'

const SHOWN_HANDOFFS = 2

export const memberName = (member: TeamMember) => member.name.charAt(0).toUpperCase() + member.name.slice(1)

export const memberLine = (member: TeamMember) => member.step ?? (member.state === 'waiting' ? member.role : 'Finished')

export const recentHandoffs = (lab: LabRun) => (lab.handoffs ?? []).slice(-SHOWN_HANDOFFS).reverse()

export const handoffLine = (handoff: Handoff) => `${handoff.from} → ${handoff.to}: ${handoff.task}`
