import { ArrowLeft } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { getOverview } from '../api/cofounders'
import type { Overview } from '../api/cofounders'
import { TOPIC_LABELS, labelOf } from '../api/profile'
import type { TopicName } from '../api/profile'
import { messageOf } from '../errors'
import type { CofoundersState } from '../hooks/useCofounders'
import { Avatar } from './Avatar'
import { ConnectPanel } from './ConnectPanel'
import { ErrorNotice } from './ErrorNotice'
import { LeaveConnection } from './LeaveConnection'
import { PersonName } from './PersonName'
import { RequestPanel } from './RequestPanel'
import { StillUnknown } from './StillUnknown'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  personId: string
  state: CofoundersState
  listHref: string
  onOpenInterview: () => void
}

const OPEN = ['pending', 'interviewing', 'interviewed', 'accepted']

const TOPICS: TopicName[] = ['real_need', 'stated_need', ...TOPIC_LABELS.map(([name]) => name)]

function titleOf(topic: TopicName, name: string) {
  if (topic === 'real_need') return `What ${name} really needs`
  if (topic === 'stated_need') return `What ${name} asked for`
  return topic === 'story' ? 'Story' : labelOf(topic)
}

export function PersonOverview(props: Props) {
  const { personId, state, listHref, onOpenInterview } = props
  const [overview, setOverview] = useState<Overview | null>(null)
  const [error, setError] = useState<string | null>(null)
  const { data, busy } = state
  const connection = data?.connections.find((c) => c.person.id === personId)
  const suggestion = data?.suggestions.find((s) => s.person.id === personId)

  const load = useCallback(
    () =>
      getOverview(personId).then(setOverview, (failure: unknown) => setError(messageOf(failure))),
    [personId],
  )

  useEffect(() => void load(), [load])

  function retry() {
    setError(null)
    void load()
  }

  const topics = [...new Set(TOPICS)].filter((topic) => overview?.summaries[topic])
  const name = overview ? overview.person.name : ''
  return (
    <>
      <a className="tool" href={listHref}>
        <ArrowLeft />
        Back to all people
      </a>
      {error && <ErrorNotice message={error} onRetry={retry} />}
      {!overview && !error && <ThinkingLine label="Loading the profile" />}
      {overview && (
        <>
          <header className="card person-head">
            <Avatar name={overview.person.name} large />
            <div>
              <h2 className="person">
                <PersonName person={overview.person} />
              </h2>
              {overview.person.experience && <p>{overview.person.experience}</p>}
              {overview.is_updating && (
                <p className="muted small">{name} is updating this profile</p>
              )}
              {topics.length === 0 && <p>{name} has not shared a profile yet.</p>}
            </div>
          </header>
          {suggestion && !connection && (
            <section className="card">
              <h3>Why you match</h3>
              <p>{suggestion.reason}</p>
              <StillUnknown text={suggestion.concern} />
            </section>
          )}
          {connection && (
            <RequestPanel
              connection={connection}
              busy={busy !== null}
              onOpenInterview={onOpenInterview}
              onAskSample={() => state.answerForSample(connection.id)}
              onAct={(action) => {
                // Someone whose request was declined can no longer be seen.
                if (action === 'decline') location.hash = listHref
                if (action === 'accept') onOpenInterview()
                void state.act(connection.id, action)
              }}
            />
          )}
          {suggestion && !connection && (
            <ConnectPanel
              name={overview.person.name}
              introduction={suggestion.introduction}
              busy={busy !== null}
              onConnect={() => state.connect(personId)}
            />
          )}
          <div className="cards two">
            {topics.map((topic) => (
              <section key={topic} className="card">
                <h3>{titleOf(topic, name)}</h3>
                <p>{overview.summaries[topic]}</p>
              </section>
            ))}
          </div>
          <div className="choices person-foot">
            <a className="link" href={`#help/${personId}`}>
              Report a problem with {name}
            </a>
            {connection && OPEN.includes(connection.status) && (
              <LeaveConnection
                connection={connection}
                busy={busy !== null}
                onEnd={() => {
                  // The details of an ended connection can no longer be seen.
                  location.hash = '#connections'
                  void state.act(connection.id, 'end')
                }}
              />
            )}
          </div>
        </>
      )}
    </>
  )
}
