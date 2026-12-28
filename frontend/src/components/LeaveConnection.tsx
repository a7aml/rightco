import { useState } from 'react'
import { firstName } from '../api/cofounders'
import type { Connection } from '../api/cofounders'

interface Props {
  connection: Connection
  busy: boolean
  onEnd: () => void
}

/** The question can open below the screen, and focus brings it into view. */
const focus = (element: HTMLElement | null) => element?.focus()

/** Ending a connection, which either person can do at any time. */
export function LeaveConnection({ connection, busy, onEnd }: Props) {
  const [checking, setChecking] = useState(false)
  const name = firstName(connection.person.name)

  if (!checking) {
    return (
      <button className="link" onClick={() => setChecking(true)}>
        End connection
      </button>
    )
  }
  return (
    <section ref={focus} tabIndex={-1} className="card finish">
      <h3>End your connection with {name}?</h3>
      <p>
        You and {name} can no longer read each other’s profile or write to each other. Rightco never
        suggests the two of you to each other again. You cannot undo this.
      </p>
      <div className="choices">
        <button className="primary" onClick={onEnd} disabled={busy}>
          End connection
        </button>
        <button className="link" onClick={() => setChecking(false)} disabled={busy}>
          Cancel
        </button>
      </div>
    </section>
  )
}
