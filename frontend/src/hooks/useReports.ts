import { useCallback, useEffect, useState } from 'react'
import { getReportsToReview, reviewReport } from '../api/reports'
import type { ReportStatus, ReviewReport } from '../api/reports'
import { messageOf } from '../errors'

/** The reports a reviewer can read, either the open or the solved ones. */
export function useReports(solved: boolean) {
  const [reports, setReports] = useState<ReviewReport[] | null>(null)
  const [hasMore, setHasMore] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(
    async (before?: number) => {
      try {
        const page = await getReportsToReview(solved, before)
        setReports((known) => (before && known ? [...known, ...page.reports] : page.reports))
        setHasMore(page.has_more)
        setError(null)
      } catch (failure) {
        setError(messageOf(failure))
      }
    },
    [solved],
  )

  useEffect(() => {
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    void load()
  }, [load])

  async function review(id: number, status: ReportStatus, answer: string) {
    await reviewReport(id, status, answer)
    const stays = (status === 'solved') === solved
    setReports(
      (known) =>
        known &&
        known
          .filter((report) => stays || report.id !== id)
          .map((report) => (report.id === id ? { ...report, status, answer } : report)),
    )
  }

  return { reports, hasMore, error, load, review }
}
