import type { ReactNode } from 'react'
import { Headline } from './Headline'

const STEPS = [
  { title: 'Talk', text: 'Answer one question at a time, in your own words.' },
  { title: 'See your real need', text: 'Find out who you actually need, and why.' },
  { title: 'Meet your match', text: 'Get introduced to the right person.' },
]

interface Props {
  buttonLabel: string
  /** True until we know whether to say "Start talking" or "Continue". */
  loading: boolean
  onOpen: () => void
  account: ReactNode
  notice?: ReactNode
}

export function HomePage({ buttonLabel, loading, onOpen, account, notice }: Props) {
  return (
    <>
      <div className="hero">
        <header>
          <span className="brand">Rightco</span>
          {account}
        </header>
        <main>
          <Headline />
          <p className="lead">
            Talk to an AI agent that gets to know you, challenges your thinking, and finds the right
            person.
          </p>
          <button className="primary" onClick={onOpen} disabled={loading}>
            {buttonLabel}
          </button>
          {notice}
        </main>
      </div>
      <ol className="steps">
        {STEPS.map((step) => (
          <li key={step.title}>
            <h2>{step.title}</h2>
            <p>{step.text}</p>
          </li>
        ))}
      </ol>
    </>
  )
}
