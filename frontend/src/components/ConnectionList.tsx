import type { Connection, Suggestion } from '../api/cofounders'
import { PersonName } from './PersonName'

interface Props {
  connections: Connection[]
  suggestions: Suggestion[]
  onOpen: (personId: string) => void
  onOpenChat: (personId: string) => void
}

const SENT: Record<Connection['status'], string> = {
  pending: 'Waiting for their answer',
  interviewing: 'Your agent is interviewing them',
  interviewed: 'The interview is done. Your decision',
  accepted: 'Your co-founder',
  declined: 'They declined',
  rejected: 'You decided not to continue',
  closed: 'Closed, because one of you found a co-founder',
}

const RECEIVED: Record<Connection['status'], string> = {
  ...SENT,
  pending: 'Wants to connect with you',
  interviewing: 'Their agent has questions for you',
  interviewed: 'Waiting for their decision',
  rejected: 'They decided not to continue',
}

export function ConnectionList({ connections, suggestions, onOpen, onOpenChat }: Props) {
  const reasonFor = (personId: string) =>
    suggestions.find((suggestion) => suggestion.person.id === personId)?.reason

  return (
    <section className="connections">
      {connections.some(({ project }) => project) && (
        <p className="muted">
          Each project was written by an agent to its own person, so “you” means them.
        </p>
      )}
      <ul>
        {connections.map((connection) => (
          <ConnectionItem
            key={connection.id}
            connection={connection}
            reason={reasonFor(connection.person.id)}
            onOpen={() => onOpen(connection.person.id)}
            onOpenChat={() => onOpenChat(connection.person.id)}
          />
        ))}
      </ul>
    </section>
  )
}

interface ItemProps {
  connection: Connection
  /** Only known until a new search replaces the suggestions. */
  reason: string | undefined
  onOpen: () => void
  onOpenChat: () => void
}

function ConnectionItem({ connection, reason, onOpen, onOpenChat }: ItemProps) {
  const { person, sent_by_me, status, project, introduction } = connection
  const introducedBy = sent_by_me ? 'Your agent wrote' : 'Their agent wrote'

  return (
    <li>
      <h2>
        <PersonName person={person} />
      </h2>
      <p className="connection-status">{(sent_by_me ? SENT : RECEIVED)[status]}</p>
      <dl>
        <dt>Project</dt>
        <dd>{project ? `“${project}”` : 'They are changing their profile right now.'}</dd>
        <dt>{reason ? 'Why you match' : introducedBy}</dt>
        <dd>{reason ?? introduction}</dd>
      </dl>
      <div className="connection-actions">
        {status === 'accepted' && (
          <button className="primary" aria-label={`Chat with ${person.name}`} onClick={onOpenChat}>
            Chat
          </button>
        )}
        <button className="link" aria-label={`Open ${person.name}`} onClick={onOpen}>
          Open
        </button>
      </div>
    </li>
  )
}
