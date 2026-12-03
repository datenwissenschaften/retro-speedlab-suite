import type { Report } from '@/types/domain'
import { words } from '@shared/naming'
import { reportTitle } from '@shared/time'

export const reportLabel = (report: Report) => `${words(report.game)} · ${reportTitle(report.name)}`
