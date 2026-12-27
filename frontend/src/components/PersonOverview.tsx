import { ArrowLeft } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { getOverview } from '../api/cofounders'
import type { Overview } from '../api/cofounders'
import { TOPIC_LABELS } from '../api/profile'
import type { TopicName } from '../api/profile'
import { messageOf } from '../errors'
import type { CofoundersState } from '../hooks/useCofounders'
import { ConnectPanel } from './ConnectPanel'
import { ErrorNotice } from './ErrorNotice'
import { PersonName } from './PersonName'
import { RequestPanel } from './RequestPanel'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  personId: string
  state: CofoundersState
  onClose: () => void
  onOpenInterview: () => void
  onOpenChat: () => void
}

const LABELS: [TopicName, string][] = [['stated_need', 'What they asked for'], ...TOPIC_LABELS]

const labelOf = (name: TopicName, label: string) =>
  ({ story: 'Story', real_need: 'What they really need' })[name as string] ?? label

export function PersonOverview(props: Props) {
  const { personId, state, onClose, onOpenInterview, onOpenChat } = props
  const [overview, setOverview] = useState<Overview | null>(null)
  const [error, setError] = useState<string | null>(null)
  const { data, busy } = state
  const connection = data?.connections.find((c) => c.person.id === personId)
  const suggestion = data?.suggestions.find((s) => s.person.id === personId)
  const hasCofounder = data?.connections.some((c) => c.status === 'accepted')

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

  const topics = LABELS.filter(([name]) => overview?.summaries[name])
  return (
    <>
      <button className="tool" onClick={onClose}>
        <ArrowLeft />
        Back to all people
      </button>
      {error && <ErrorNotice message={error} onRetry={retry} />}
      {!overview && !error && <ThinkingLine label="Loading the profile" />}
      {overview && (
        <>
          <h2 className="person">
            <PersonName person={overview.person} />
          </h2>
          <p className="muted">
            {topics.length > 0
              ? `Their agent wrote this to them, so “you” means ${overview.person.name}.`
              : 'They are changing their profile right now. Please come back later.'}
          </p>
          {suggestion && !connection && (
            <div className="on-pale why">
              <p>{suggestion.reason}</p>
              <p>To talk about: {suggestion.concern}</p>
            </div>
          )}
          {topics.map(([name, label]) => (
            <section key={name} className="field">
              <h3>{labelOf(name, label)}</h3>
              <p>{overview.summaries[name]}</p>
            </section>
          ))}
          {connection && (
            <RequestPanel
              connection={connection}
              busy={busy !== null}
              onOpenInterview={onOpenInterview}
              onOpenChat={onOpenChat}
              onAct={(action) => {
                // A declined person can no longer be seen.
                if (action === 'decline') onClose()
                if (action === 'accept') onOpenInterview()
                void state.act(connection.id, action)
              }}
            />
          )}
          {suggestion && !connection && !hasCofounder && (
            <ConnectPanel
              name={overview.person.name}
              introduction={suggestion.introduction}
              busy={busy !== null}
              onConnect={() => state.connect(personId)}
            />
          )}
        </>
      )}
    </>
  )
}
