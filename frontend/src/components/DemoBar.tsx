import { RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { STEPS, startDemo } from '../demo'
import type { Progress } from '../demo'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'

interface Props {
  progress: Progress
  /** Founders who wait for an answer from the visitor. */
  waiting: number
}

/** Shows a visitor of the demo where they are, what to do next, and how to begin again. */
export function DemoBar({ progress, waiting }: Props) {
  const [starting, setStarting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { step, href, done } = progress

  async function startAgain() {
    setStarting(true)
    setError(null)
    try {
      await startDemo()
      location.hash = '#chat'
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setStarting(false)
    }
  }

  return (
    <section className="demo-bar on-pale" aria-label="Demo">
      <div className="demo-now">
        <p role="status">
          <strong>{done ? 'Task complete' : `Step ${step + 1} of 5: ${STEPS[step].name}`}</strong>{' '}
          {!done && STEPS[step].hint}
        </p>
        {location.hash !== href && (
          <a className="link" href={href}>
            {done ? 'See the result' : 'Go to this step'}
          </a>
        )}
        {waiting > 0 && (
          <a className="link" href="#connections">
            {waiting} {waiting === 1 ? 'request' : 'requests'} for Maya
          </a>
        )}
        <button className="link" onClick={startAgain} disabled={starting}>
          <RotateCcw />
          Start again
        </button>
      </div>
      <ol>
        {STEPS.map(({ name }, index) => (
          <li
            key={name}
            className={done || index < step ? 'passed' : undefined}
            aria-current={!done && index === step ? 'step' : undefined}
          >
            {index + 1}. {name}
          </li>
        ))}
      </ol>
      <p className="small">
        This is a demo. Your answers go to OpenAI. Please do not write private information.
      </p>
      {error && <ErrorNotice message={error} />}
    </section>
  )
}
