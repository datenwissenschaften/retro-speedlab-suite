type PipelineId = 'search' | 'verifier' | 'ship'

export interface PipelineStep {
  id: PipelineId
  title: string
  summary: string
}

export const PIPELINE: PipelineStep[] = [
  { id: 'search', title: 'Search', summary: 'I try millions of button presses, frame by frame.' },
  { id: 'verifier', title: 'Verify', summary: 'A new part counts only if the whole run replays from power-on.' },
  { id: 'ship', title: 'Ship', summary: 'The proven run goes live. Then I hunt for fewer frames.' },
]
