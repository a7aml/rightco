import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'
import { ApiError, getSession, refreshSession, subscribeToSession } from '../api/client'
import { messageOf } from '../errors'

/** The logged-in user, restored from the refresh cookie when the page loads. */
export function useAuth() {
  const session = useSyncExternalStore(subscribeToSession, getSession)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const restore = useCallback(async () => {
    try {
      await refreshSession()
    } catch (failure) {
      // A 401 only means that nobody is logged in here.
      const isLoggedOut = failure instanceof ApiError && failure.status === 401
      if (!isLoggedOut) setError(messageOf(failure))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    void restore()
  }, [restore])

  function retry() {
    setLoading(true)
    setError(null)
    void restore()
  }

  return { user: session?.user ?? null, testMode: session?.test_mode ?? false, loading, error, retry }
}
