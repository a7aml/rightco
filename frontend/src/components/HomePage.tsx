import type { ReactNode } from 'react'
import { Headline } from './Headline'
import { LandingSections } from './LandingSections'
import { SampleConversation } from './SampleConversation'

interface Props {
  /** True until we know whether somebody is logged in. */
  loading: boolean
  onOpen: () => void
  account: ReactNode
  notice?: ReactNode
}

export function HomePage({ loading, onOpen, account, notice }: Props) {
  const action = (
    <button className="primary" onClick={onOpen} disabled={loading}>
      Start talking
    </button>
  )

  return (
    <div className="landing">
      <header className="on-navy">
        <span className="brand">Right.co</span>
        {account}
      </header>
      <main>
        <section className="hero on-navy">
          <div>
            <Headline />
            <p className="lead">
              Talk to Right.co AI. It gets to know you, challenges your thinking, and shows you who you
              really need.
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
