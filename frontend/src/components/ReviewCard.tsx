import { useId, useState } from 'react'
import type { SubmitEvent } from 'react'
import { CATEGORIES, STATUSES } from '../api/reports'
import type { ReportStatus, ReviewReport } from '../api/reports'
import { messageOf } from '../errors'
import { formatFull } from '../time'
import { ErrorNotice } from './ErrorNotice'

interface Props {
  report: ReviewReport
  onReview: (id: number, status: ReportStatus, answer: string) => Promise<void>
}

/** One report, with the reviewer's decision and answer. */
export function ReviewCard({ report, onReview }: Props) {
  const id = useId()
  const [status, setStatus] = useState(report.status)
  const [answer, setAnswer] = useState(report.answer)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const isChanged = status !== report.status || answer.trim() !== report.answer
  const { person_name, reporter_name, category } = report

  async function submit(event: SubmitEvent) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await onReview(report.id, status, answer.trim())
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setSaving(false)
    }
  }

  return (
    <li className="card report">
      <div className="report-head">
        <h2>{CATEGORIES[category]}</h2>
        <span className="badge">{STATUSES[report.status]}</span>
      </div>
      <p className="muted small">
        From {reporter_name}
        {person_name && `, about ${person_name}`}
        {category === 'person' && !person_name && ', no linked account'},{' '}
        <time dateTime={report.created_at}>{formatFull(report.created_at)}</time>
      </p>
      <p className="written">{report.details}</p>
      {report.messages.length > 0 && (
        <details>
          <summary>Messages {reporter_name} chose to include</summary>
          <ol>
            {report.messages.map((message, index) => (
              <li key={index}>
                <strong>
                  {message.is_reporter ? reporter_name : (person_name ?? 'Deleted account')}
                </strong>{' '}
                <span className="written">{message.content}</span>
              </li>
            ))}
          </ol>
        </details>
      )}
      <form className="report-form" onSubmit={submit}>
        <div className="form-field">
          <label htmlFor={`${id}-status`}>Status</label>
          <select
            id={`${id}-status`}
            value={status}
            onChange={({ target }) => setStatus(target.value as ReportStatus)}
          >
            {Object.entries(STATUSES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </div>
        <div className="form-field">
          <label htmlFor={`${id}-answer`}>Answer to {reporter_name}</label>
          <textarea
            id={`${id}-answer`}
            rows={2}
            maxLength={2000}
            value={answer}
            onChange={({ target }) => setAnswer(target.value)}
          />
        </div>
        {error && <ErrorNotice message={error} />}
        <button className="primary" type="submit" disabled={saving || !isChanged}>
          Save
        </button>
      </form>
    </li>
  )
}
