export interface ProofWidget {
  reset: () => void
  verify: () => Promise<{ payload: string } | null>
}

export class ProofFailed extends Error {
  constructor() {
    super('The browser could not solve the proof of work')
  }
}

// A solution the ask app accepts once; the widget fetches a new challenge after each reset.
export async function proofOf(widget: ProofWidget): Promise<string> {
  widget.reset()
  const solved = await widget.verify()
  if (solved === null) throw new ProofFailed()
  return solved.payload
}
