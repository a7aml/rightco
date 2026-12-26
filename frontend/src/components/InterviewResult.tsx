import type { InterviewSummary } from '../api/cofounders'

const LABELS = {
  aligned: 'Aligned',
  partly: 'Partly aligned',
  not_aligned: 'Not aligned',
}

export function InterviewResult({ result }: { result: InterviewSummary }) {
  return (
    <div className="on-pale why">
      <h3>Interview result: {LABELS[result.alignment]}</h3>
      <p>{result.summary}</p>
      <p className="muted">Written by AI from the interview answers. It can be wrong.</p>
    </div>
  )
}
