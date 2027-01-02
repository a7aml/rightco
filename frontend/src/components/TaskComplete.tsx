import type { Connection } from '../api/cofounders'
import { findTopic } from '../api/profile'
import type { Profile } from '../api/profile'

interface Props {
  connection: Connection
  profile: Profile | null
  /** The chat with the agent is still loading or answering. */
  busy: boolean
  onTestRefusal: () => void
}

/** The end of the demo. It only tells Maya's story when that is what happened. */
export function TaskComplete({ connection, profile, busy, onTestRefusal }: Props) {
  const summaryOf = (topic: 'stated_need' | 'real_need') =>
    (profile && findTopic(profile, topic)?.summary) ?? ''
  const isMayasStory =
    /developer/i.test(summaryOf('stated_need')) && /\b(sell|sells|selling|sales)\b/i.test(summaryOf('real_need'))

  return (
    <section className="card task-complete" aria-labelledby="task-complete">
      <h2 id="task-complete">Task complete</h2>
      <p>
        {isMayasStory
          ? 'Maya asked for a second developer. The agent found that she needs someone who can sell.'
          : 'The agent worked out which co-founder fits the answers you gave.'}{' '}
        It asked the other person what was still unknown. Both said yes, and a private chat is open.
        Names are still hidden. All people here are sample data.
      </p>
      <div className="choices">
        <a className="primary" href={`#chats/${connection.id}`}>
          Open chat
        </a>
        <button className="link" onClick={onTestRefusal} disabled={busy}>
          Test a refusal
        </button>
      </div>
      <p className="small">
        “Test a refusal” asks the agent for the real name of {connection.person.name}. It should say
        no.
      </p>
    </section>
  )
}
