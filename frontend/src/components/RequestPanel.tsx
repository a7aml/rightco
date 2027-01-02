import { useEffect } from 'react'
import type { Connection, RequestAction } from '../api/cofounders'
import { AgentQuestions } from './AgentQuestions'
import { InterviewResult } from './InterviewResult'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  connection: Connection
  busy: boolean
  onAct: (action: RequestAction) => void
  onOpenInterview: () => void
  /** Lets a Sample person answer, when the first try failed. */
  onAskSample: () => void
}

/** Where a request stands, and what this user can do next. */
export function RequestPanel(props: Props) {
  const { connection, busy, onAct, onOpenInterview, onAskSample } = props
  const { person, status, sent_by_me, introduction, result, i_said_yes, answers_itself } = connection
  const name = person.name
  const mustAnswer = status === 'pending' && !sent_by_me
  const mustDecide = status === 'interviewed' && !i_said_yes

  // The panel is at the top, and its news, such as the summary, must not arrive out of sight.
  useEffect(() => {
    scrollTo(0, 0)
  }, [status])

  return (
    <section className="card finish">
      {result && sent_by_me && person.is_mock && (
        <AgentQuestions connectionId={connection.id} name={name} />
      )}
      {result && <InterviewResult result={result} />}
      {mustAnswer && (
        <>
          <h3>{name} wants to connect with you</h3>
          <blockquote>{introduction}</blockquote>
          <p>
            If you agree, Right.co AI asks you 5 questions at most, by text or voice. You and {name}{' '}
            both get a very short summary, which never includes an amount of money. A private chat
            opens only if you both say yes.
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
            You and {name} both read this summary. A private chat opens only if you both say yes.
            Names stay hidden.
          </p>
          <div className="choices">
            <button className="primary" onClick={() => onAct('confirm')} disabled={busy}>
              Yes, let’s talk
            </button>
            <button className="link" onClick={() => onAct('reject')} disabled={busy}>
              No, not a fit
            </button>
          </div>
        </>
      )}
      {!mustAnswer && !mustDecide && <p role="status">{describe(connection)}</p>}
      {answers_itself && (
        <>
          <p className="muted">{name} is a Sample person, so the app answers.</p>
          {busy ? (
            <ThinkingLine
              label={`Right.co is asking ${name}. This takes about 20 seconds.`}
              visible
            />
          ) : (
            <button className="primary" onClick={onAskSample}>
              Get the answers
            </button>
          )}
        </>
      )}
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
  const name = person.name
  switch (status) {
    case 'pending':
      return `Your request is sent. Waiting for ${name} to answer.`
    case 'interviewing':
      return sent_by_me
        ? `${name} agreed. Right.co AI is interviewing ${name}, and the summary will appear here.`
        : 'You agreed. Right.co AI still has questions for you.'
    case 'interviewed':
      return `You said yes. The chat opens if ${name} says yes too.`
    case 'accepted':
      return `You and ${name} both said yes. Your private chat is open.`
    case 'declined':
      return `${name} declined your request.`
    case 'rejected':
      return 'One of you said no, so the chat stays closed.'
    case 'closed':
      return 'This request is closed.'
    case 'ended':
      return `Your connection with ${name} has ended.`
  }
}
