import { useCallback, useEffect, useRef, useState } from 'react'
import { startDemo } from '../demo'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  /** True until we know whether somebody is logged in. */
  loading: boolean
  /** Somebody with a real account, who would be logged out. */
  isLoggedIn: boolean
}

/** Starts a demo at once, without a form. */
export function DemoStart({ loading, isLoggedIn }: Props) {
  const [error, setError] = useState<string | null>(null)
  const hasStarted = useRef(false)

  const start = useCallback(() => {
    hasStarted.current = true
    setError(null)
    startDemo().catch((failure: unknown) => setError(messageOf(failure)))
  }, [])

  useEffect(() => {
    // React repeats effects in development, and a second start would make a second account.
    // oxlint-disable-next-line react/set-state-in-effect
    if (!loading && !isLoggedIn && !hasStarted.current) start()
  }, [loading, isLoggedIn, start])

  return (
    <main className="loading">
      <h1>Right.co demo</h1>
      {error && <ErrorNotice message={error} onRetry={start} />}
      {!error && isLoggedIn && (
        <>
          <p>You are logged in. The demo uses a sample account, so starting it logs you out here.</p>
          <div className="choices">
            <button className="primary" onClick={start}>
              Start the demo
            </button>
            <a className="link" href="/">
              Back to my account
            </a>
          </div>
        </>
      )}
      {!error && !isLoggedIn && (
        <ThinkingLine label="Starting your demo. This takes a few seconds." visible />
      )}
    </main>
  )
}
