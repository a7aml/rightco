import type { Connection } from '../api/cofounders'

interface Props {
  connection: Connection
  busy: boolean
  onAnswer: (answer: 'accept' | 'decline') => void
}

export function RequestPanel({ connection, busy, onAnswer }: Props) {
  const { person, status, sent_by_me, introduction } = connection
  if (status === 'accepted') {
    return (
      <p className="finish" role="status">
        You and {person.name} are co-founders. You can both see each other’s money details now.
      </p>
    )
  }
  if (status === 'declined') return <p className="finish">{person.name} declined your request.</p>
  if (status === 'closed') return <p className="finish">This request is closed.</p>
  if (sent_by_me) {
    return (
      <p className="finish" role="status">
        Your request is sent. Waiting for {person.name} to answer.
      </p>
    )
  }
  return (
    <section className="finish">
      <h3>A message from {person.name}’s agent</h3>
      <blockquote>{introduction}</blockquote>
      <p>
        If you accept, you become co-founders, you both see each other’s money details, and your
        other requests close.
      </p>
      <div className="choices">
        <button className="primary" onClick={() => onAnswer('accept')} disabled={busy}>
          Accept
        </button>
        <button className="link" onClick={() => onAnswer('decline')} disabled={busy}>
          Decline
        </button>
      </div>
    </section>
  )
}
