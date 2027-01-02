import { useCallback, useEffect, useState } from 'react'
import { getSampleInterview } from '../api/cofounders'
import type { SampleTurn } from '../api/cofounders'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'
import { ThinkingLine } from './ThinkingLine'

/** What the agent asked a Sample person. The answers of a real person are never shown. */
export function AgentQuestions({ connectionId, name }: { connectionId: string; name: string }) {
  const [turns, setTurns] = useState<SampleTurn[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(
    () =>
      getSampleInterview(connectionId).then(setTurns, (failure: unknown) =>
        setError(messageOf(failure)),
      ),
    [connectionId],
  )

  useEffect(() => void load(), [load])

  function retry() {
    setError(null)
    void load()
  }

  if (error) return <ErrorNotice message={error} onRetry={retry} />
  if (!turns) return <ThinkingLine label="Loading the questions" />
  return (
    <section className="asked">
      <h3>What Right.co AI asked {name}</h3>
      <ol>
        {turns.map(({ question, answer }) => (
          <li key={question}>
            <p>
              <strong>{question}</strong>
            </p>
            <p>{answer}</p>
          </li>
        ))}
      </ol>
      <p className="muted small">{name} is a Sample person, so the AI also wrote the answers.</p>
    </section>
  )
}
