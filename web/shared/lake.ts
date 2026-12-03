import { countLabel } from './naming'

type Layer = 'bronze' | 'silver' | 'gold' | 'live'
type Store = 'home-lab' | 'lake'
type JobStatus = 'success' | 'failed'
type LineagePage = 'home' | 'progress' | 'data'

interface LakeTable {
  table: string
  layer: Layer
  store: Store
  rows: number
  bytes: number
  files: number
  version: number
  modified_at: string
  measured_at: string
}

interface SinceYesterday {
  table: string
  versions: number
  rows_before: number
  rows_now: number
}

interface JobRun {
  dag: string
  run_id: string
  job: string
  started_at: string
  finished_at: string
  seconds: number
  status: JobStatus
  rows: number
}

interface DagRun {
  dag: string
  run_id: string
  started_at: string
  finished_at: string
  seconds: number
  status: JobStatus
  jobs: number
}

interface StreamStatus {
  events_per_minute: number
  lag_seconds: number
  lag_max_seconds: number
  last_event_at: string
  updated_at: string
}

interface SourceStatus {
  source: string
  stream: string
  last_ingest_at: string
  last_records: number
  total_records: number
}

export interface SourceNumber {
  source: string
  metric: string
  label: string
  value: number
  unit: string
  window: string
  computed_at: string
}

interface Lineage {
  page: LineagePage
  value: string
  endpoint: string
  table: string
}

interface LineageNode {
  node: string
  kind: string
}

interface LineageEdge {
  source: string
  target: string
  job: string
  last_run_at: string
}

export interface Platform {
  repository: string
  tables: LakeTable[]
  since_yesterday: SinceYesterday[]
  jobs: JobRun[]
  dag_runs: DagRun[]
  stream: StreamStatus | null
  sources: SourceStatus[]
  source_numbers: SourceNumber[]
  lineage: Lineage[]
  lineage_nodes: LineageNode[]
  lineage_edges: LineageEdge[]
}

const SOURCE_NAMES: Record<string, string> = {
  backend: 'Backend',
  bluesky: 'Bluesky',
  bugsink: 'Bugsink',
  discord: 'Discord',
  github: 'GitHub',
  itch: 'itch.io',
  streamelements: 'StreamElements',
  tempo: 'Tempo',
  twitch: 'Twitch',
  umami: 'Umami',
  uptime: 'Uptime Kuma',
  youtube: 'YouTube',
}

export const sourceName = (source: string) => (source in SOURCE_NAMES ? SOURCE_NAMES[source] : source)

export const numberLabel = (number: SourceNumber) =>
  `${Number.isInteger(number.value) ? countLabel(number.value) : number.value.toFixed(1)} ${number.unit}`.trim()
