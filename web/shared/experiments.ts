type Verdict = 'better' | 'worse' | 'no clear change' | 'not enough data yet'

export interface EstimatedMetric {
  metric: string
  better: 'higher' | 'lower'
  control_n: number
  treatment_n: number
  enough: boolean
  control_estimate: number | null
  treatment_estimate: number | null
  effect: number | null
  ci_lower: number | null
  ci_upper: number | null
  confidence: number | null
  p_value: number | null
  verdict: Verdict
}

export interface ExperimentMetric extends EstimatedMetric {
  holm_p: number | null
  bh_p: number | null
}

export interface LabExperiment {
  game: string
  stamp: string
  changed_at: string
  computed_at: string
  metrics: ExperimentMetric[]
}

const METRICS: Record<string, string> = {
  frames_saved_per_hour: 'Frames saved per searched hour',
  crossing_rate: 'Attempts that crossed into a new state',
  record_hour_rate: 'Searched hours with a new record',
  verify_failure_rate: 'Won runs that did not replay',
}

const RATES = new Set(['crossing_rate', 'record_hour_rate', 'verify_failure_rate'])
const PERCENT = 100

export const metricName = (metric: string) => (metric in METRICS ? METRICS[metric] : metric)

const shown = (metric: string, value: number) =>
  RATES.has(metric) ? `${(value * PERCENT).toFixed(1)}%` : value.toFixed(1)

const signed = (metric: string, value: number) => `${value > 0 ? '+' : ''}${shown(metric, value)}`

export const estimateLabel = (metric: EstimatedMetric) =>
  metric.control_estimate === null || metric.treatment_estimate === null
    ? null
    : `${shown(metric.metric, metric.control_estimate)} → ${shown(metric.metric, metric.treatment_estimate)}`

export const intervalLabel = (metric: EstimatedMetric) =>
  metric.ci_lower === null || metric.ci_upper === null || metric.confidence === null
    ? null
    : `${Math.round(metric.confidence * PERCENT)}% interval ${signed(metric.metric, metric.ci_lower)} to ${signed(metric.metric, metric.ci_upper)}`

export const judged = (experiment: LabExperiment) => experiment.metrics.some((metric) => metric.enough)
