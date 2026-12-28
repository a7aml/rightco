import type { ReactNode } from 'react'
import { firstName } from '../api/cofounders'
import type { Connection } from '../api/cofounders'
import { Avatar } from './Avatar'
import { PersonName } from './PersonName'

type Status = Connection['status']

const SENT: Record<Status, string> = {
  pending: 'Waiting for an answer',
  interviewing: 'Interview in progress',
  interviewed: 'Your decision',
  accepted: 'Your co-founder',
  declined: 'Request declined',
  rejected: 'You decided not to continue',
  closed: 'Closed',
  ended: 'Connection ended',
}

const RECEIVED: Record<Status, string> = {
  ...SENT,
  pending: 'Wants to connect with you',
  interviewing: 'Your interview is open',
  interviewed: 'Waiting for a decision',
  rejected: 'Decided not to continue',
}

interface Props {
  connection: Connection
  /** Only known until a new search replaces the suggestions. */
  reason: string | undefined
  onOpenInterview: () => void
}

export function ConnectionCard({ connection, reason, onOpenInterview }: Props) {
  const { person, sent_by_me, status, project, is_updating } = connection
  const name = firstName(person.name)
  const details = `#connections/${person.id}`

  return (
    <li className="card connection">
      <div className="person-head">
        <Avatar name={person.name} />
        <h2>
          <PersonName person={person} />
        </h2>
        <span className={`badge ${status}`}>{(sent_by_me ? SENT : RECEIVED)[status]}</span>
      </div>
      {status !== 'ended' && (
        <>
          <div>
            <h3>Project</h3>
            <p>{project ?? `${name} has not shared a project yet.`}</p>
            {is_updating && <p className="muted small">{name} is updating this profile</p>}
          </div>
          <WhyYouMatch connection={connection} reason={reason} name={name} />
        </>
      )}
      <div className="card-actions">
        <MainAction
          connection={connection}
          details={details}
          onOpenInterview={onOpenInterview}
        />
      </div>
    </li>
  )
}

function WhyYouMatch({ connection, reason, name }: Omit<Props, 'onOpenInterview'> & { name: string }) {
  const { user_brings, person_brings, introduction, sent_by_me } = connection
  if (user_brings && person_brings) {
    return (
      <section>
        <h3>Why you match</h3>
        <dl className="brings">
          <div>
            <dt>You bring</dt>
            <dd>{user_brings}</dd>
          </div>
          <div>
            <dt>{name} brings</dt>
            <dd>{person_brings}</dd>
          </div>
        </dl>
      </section>
    )
  }
  const messageTitle = sent_by_me ? `Your message to ${name}` : `The message from ${name}`
  return (
    <section>
      <h3>{reason ? 'Why you match' : messageTitle}</h3>
      <p>{reason ?? introduction}</p>
    </section>
  )
}

interface ActionProps {
  connection: Connection
  details: string
  onOpenInterview: () => void
}

/** The one thing to do next, named after what it does. */
function MainAction({ connection, details, onOpenInterview }: ActionProps): ReactNode {
  const { id, person, status, sent_by_me } = connection
  const nameOf = (action: string) => `${action}: ${person.name}`
  const seeDetails = (
    <a className="link" href={details} aria-label={nameOf('See details')}>
      See details
    </a>
  )

  if (status === 'ended') {
    return (
      <a
        className="link"
        href={`#help/${person.id}`}
        aria-label={nameOf('Report a problem')}
      >
        Report a problem
      </a>
    )
  }
  if (status === 'accepted') {
    return (
      <>
        <a className="primary" href={`#chats/${id}`} aria-label={nameOf('Open chat')}>
          Open chat
        </a>
        {seeDetails}
      </>
    )
  }
  if (status === 'interviewing' && !sent_by_me) {
    return (
      <>
        <button
          className="primary"
          aria-label={nameOf('Continue interview')}
          onClick={onOpenInterview}
        >
          Continue interview
        </button>
        {seeDetails}
      </>
    )
  }
  let action = 'See details'
  if (status === 'pending' && !sent_by_me) action = 'Answer request'
  if (status === 'interviewed' && sent_by_me) action = 'Make your decision'
  return (
    <a className="primary" href={details} aria-label={nameOf(action)}>
      {action}
    </a>
  )
}
