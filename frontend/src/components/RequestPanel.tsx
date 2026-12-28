import { firstName } from '../api/cofounders'
import type { Connection, RequestAction } from '../api/cofounders'
import { InterviewResult } from './InterviewResult'

interface Props {
  connection: Connection
  busy: boolean
  onAct: (action: RequestAction) => void
  onOpenInterview: () => void
}

/** Where a request stands, and what this user can do next. */
export function RequestPanel(props: Props) {
  const { connection, busy, onAct, onOpenInterview } = props
  const { person, status, sent_by_me, introduction, result } = connection
  const name = firstName(person.name)
  const mustAnswer = status === 'pending' && !sent_by_me
  const mustDecide = status === 'interviewed' && sent_by_me

  return (
    <section className="card finish">
      {result && <InterviewResult result={result} />}
      {mustAnswer && (
        <>
          <h3>{name} wants to connect with you</h3>
          <blockquote>{introduction}</blockquote>
          <p>
            If you agree, Rightco AI asks you 5 questions at most, by text or voice. You and {name}{' '}
            both get a very short summary, which can include what you say about money. Then {name}{' '}
            decides.
          </p>
          <div className="choices">
            <button className="primary" onClick={() => onAct('accept')} disabled={busy}>
              Agree and start interview
            </button>
            <button className="link" onClick={() => onAct('decline')} disabled={busy}>
              Decline
            </button>
          </div>
        </>
      )}
      {mustDecide && (
        <>
          <p>
            If you become co-founders, you see {name}’s money details and {name} sees yours. Your
            other requests close.
          </p>
          <div className="choices">
            <button className="primary" onClick={() => onAct('confirm')} disabled={busy}>
              Become co-founders
            </button>
            <button className="link" onClick={() => onAct('reject')} disabled={busy}>
              Not a fit
            </button>
          </div>
        </>
      )}
      {!mustAnswer && !mustDecide && <p role="status">{describe(connection)}</p>}
      {status === 'interviewing' && !sent_by_me && (
        <button className="primary" onClick={onOpenInterview} disabled={busy}>
          Continue interview
        </button>
      )}
      {status === 'accepted' && (
        <a className="primary" href={`#chats/${connection.id}`}>
          Open chat
        </a>
      )}
    </section>
  )
}

function describe({ person, status, sent_by_me }: Connection): string {
  const name = firstName(person.name)
  switch (status) {
    case 'pending':
      return `Your request is sent. Waiting for ${name} to answer.`
    case 'interviewing':
      return sent_by_me
        ? `${name} agreed. Rightco AI is interviewing ${name}, and the summary will appear here.`
        : 'You agreed. Rightco AI still has questions for you.'
    case 'interviewed':
      return `Your interview is done. Waiting for ${name} to decide.`
    case 'accepted':
      return `You and ${name} are co-founders. You can see ${name}’s money details, and ${name} can see yours.`
    case 'declined':
      return `${name} declined your request.`
    case 'rejected':
      return sent_by_me ? 'You decided not to continue.' : `${name} decided not to continue.`
    case 'closed':
      return 'This request is closed.'
    case 'ended':
      return `Your connection with ${name} has ended.`
  }
}
