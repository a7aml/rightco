import { useCallback, useEffect, useState } from 'react'
import { CATEGORIES, STATUSES, getReports } from '../api/reports'
import type { Report } from '../api/reports'
import { messageOf } from '../errors'
import type { CofoundersState } from '../hooks/useCofounders'
import type { Drafts } from '../hooks/useDrafts'
import { formatFull } from '../time'
import { ErrorNotice } from './ErrorNotice'
import { ReportForm } from './ReportForm'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  state: CofoundersState
  drafts: Drafts
  /** The person the report is about, from the URL. */
  openId: string | null
}

/** Where the user reaches a human, and reads the answers. */
export function HelpPage({ state, drafts, openId }: Props) {
  const [reports, setReports] = useState<Report[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [sent, setSent] = useState(false)
  const { data } = state
  const connection = data?.connections.find((c) => c.person.id === openId)
  const person =
    connection?.person ?? data?.suggestions.find((s) => s.person.id === openId)?.person
  const isLoadingPerson = openId !== null && !data && !state.error

  const load = useCallback(
    () =>
      getReports().then(
        (found) => {
          setReports(found)
          setError(null)
        },
        (failure: unknown) => setError(messageOf(failure)),
      ),
    [],
  )

  useEffect(() => void load(), [load])

  function handleSent() {
    setSent(true)
    void load()
  }

  return (
    <main className="page-body help">
      <h1>Get help</h1>
      {isLoadingPerson && <ThinkingLine label="Loading" />}
      {openId && !isLoadingPerson && !person && (
        <p className="notice">We could not find this co-founder, but you can still write to us.</p>
      )}
      {!isLoadingPerson && (
        <ReportForm
          key={person?.id}
          person={person}
          hasChat={connection?.status === 'accepted' || connection?.status === 'ended'}
          draft={drafts.message(`report ${person?.id ?? ''}`)}
          onSent={handleSent}
        />
      )}
      <div role="status">
        {sent && <p className="notice">Your report is sent. The answer will appear below.</p>}
      </div>
      <h2>Your reports</h2>
      {error && <ErrorNotice message={error} onRetry={load} />}
      {!reports && !error && <ThinkingLine label="Loading your reports" />}
      {reports?.length === 0 && <p className="muted">You have not sent any reports.</p>}
      <ul className="cards">
        {reports?.map((report) => (
          <li key={report.id} className="card report">
            <div className="report-head">
              <h3>{report.person_name ?? CATEGORIES[report.category]}</h3>
              <span className="badge">{STATUSES[report.status]}</span>
            </div>
            <time className="muted small" dateTime={report.created_at}>
              {formatFull(report.created_at)}
            </time>
            <p className="written">{report.details}</p>
            {report.answer && (
              <div className="answer">
                <h4>Answer from Right.co</h4>
                <p className="written">{report.answer}</p>
              </div>
            )}
          </li>
        ))}
      </ul>
    </main>
  )
}
