import type { Connection } from '../api/cofounders'
import { PersonName } from './PersonName'

interface Props {
  connections: Connection[]
  onOpen: (personId: string) => void
}

const SENT = {
  pending: 'Waiting for their answer',
  accepted: 'Your co-founder',
  declined: 'They declined',
  closed: 'Closed, because one of you found a co-founder',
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
            <p>{!sent_by_me && status === 'pending' ? 'Wants to connect with you' : SENT[status]}</p>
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
