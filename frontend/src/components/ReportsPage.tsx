import { useState } from 'react'
import { useReports } from '../hooks/useReports'
import { ErrorNotice } from './ErrorNotice'
import { ReviewCard } from './ReviewCard'
import { ThinkingLine } from './ThinkingLine'

/** Only for reviewers. The backend checks it, so opening the link is not enough. */
export function ReportsPage() {
  const [solved, setSolved] = useState(false)
  return (
    <main className="page-body help">
      <h1>Reports</h1>
      <div className="choices" role="group" aria-label="Which reports">
        {[false, true].map((value) => (
          <button
            key={String(value)}
            className="link"
            aria-pressed={solved === value}
            onClick={() => setSolved(value)}
          >
            {value ? 'Solved' : 'Open'}
          </button>
        ))}
      </div>
      <ReportList key={String(solved)} solved={solved} />
    </main>
  )
}

function ReportList({ solved }: { solved: boolean }) {
  const { reports, hasMore, error, load, review } = useReports(solved)

  return (
    <>
      {error && <ErrorNotice message={error} onRetry={() => load()} />}
      {!reports && !error && <ThinkingLine label="Loading reports" />}
      {reports?.length === 0 && (
        <p className="notice">{solved ? 'No solved reports yet.' : 'No open reports.'}</p>
      )}
      <ul className="cards">
        {reports?.map((report) => (
          <ReviewCard key={report.id} report={report} onReview={review} />
        ))}
      </ul>
      {reports && hasMore && (
        <button className="link" onClick={() => load(reports.at(-1)?.id)}>
          Show older reports
        </button>
      )}
    </>
  )
}
