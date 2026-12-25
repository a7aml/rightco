import type { ReactNode } from 'react'
import { Headline } from './Headline'
import { LandingSections } from './LandingSections'
import { SampleConversation } from './SampleConversation'

interface Props {
  buttonLabel: string
  /** True until we know whether to say "Start talking" or "Continue". */
  loading: boolean
  onOpen: () => void
  account: ReactNode
  notice?: ReactNode
}

export function HomePage({ buttonLabel, loading, onOpen, account, notice }: Props) {
  const action = (
    <button className="primary" onClick={onOpen} disabled={loading}>
      {buttonLabel}
    </button>
  )

  return (
    <div className="landing">
      <header className="on-navy">
        <span className="brand">Rightco</span>
        {account}
      </header>
      <main>
        <section className="hero on-navy">
          <div>
            <Headline />
            <p className="lead">
              Talk to an AI agent that gets to know you, challenges your thinking, and shows you who
              you really need.
            </p>
            {action}
            {notice}
          </div>
          <SampleConversation />
        </section>
        <LandingSections action={action} />
      </main>
    </div>
  )
}
