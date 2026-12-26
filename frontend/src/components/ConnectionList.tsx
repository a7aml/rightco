import type { Connection } from '../api/cofounders'
import { PersonName } from './PersonName'

interface Props {
  connections: Connection[]
  onOpen: (personId: string) => void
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

export function ConnectionList({ connections, onOpen }: Props) {
  if (connections.length === 0) return null
  return (
    <section className="people">
      <h2>Your connections</h2>
      <ul>
        {connections.map(({ id, person, sent_by_me, status }) => (
          <li key={id}>
            <h3>
              <PersonName person={person} />
            </h3>
            <p>{(sent_by_me ? SENT : RECEIVED)[status]}</p>
            <button
              className="link"
              aria-label={`Open ${person.name}`}
              onClick={() => onOpen(person.id)}
            >
              See profile
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
