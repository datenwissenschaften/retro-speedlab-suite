import { describe, expect, it } from 'vitest'
import { estimateLabel, intervalLabel, judged, metricName, type ExperimentMetric } from './experiments'

const AT = '2026-11-15T20:00:00Z'

const metric = (name: string, enough: boolean): ExperimentMetric => ({
  metric: name,
  better: 'higher',
  control_n: 20,
  treatment_n: 14,
  enough,
  control_estimate: enough ? 0.1 : null,
  treatment_estimate: enough ? 0.25 : null,
  effect: enough ? 0.15 : null,
  ci_lower: enough ? 0.05 : null,
  ci_upper: enough ? 0.25 : null,
  confidence: enough ? 0.95 : null,
  p_value: enough ? 0.01 : null,
  holm_p: enough ? 0.02 : null,
  bh_p: enough ? 0.02 : null,
  verdict: enough ? 'better' : 'not enough data yet',
})

describe('lab experiments', () => {
  it('label rates in percent and leave out what was not estimated', () => {
    expect(metricName('crossing_rate')).toBe('Attempts that crossed into a new state')
    expect(estimateLabel(metric('crossing_rate', true))).toBe('10.0% → 25.0%')
    expect(intervalLabel(metric('crossing_rate', true))).toBe('95% interval +5.0% to +25.0%')
    expect(estimateLabel(metric('crossing_rate', false))).toBeNull()
    expect(
      judged({ game: 'g', stamp: 's', changed_at: AT, computed_at: AT, metrics: [metric('crossing_rate', false)] }),
    ).toBe(false)
  })
})
