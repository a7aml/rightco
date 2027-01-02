import type { ReactNode } from 'react'
import { forgetDemo } from '../demo'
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
    <div className="choices">
      {/* A real link, so it also works before the page has finished loading. */}
      <a className="primary" href="/demo" onClick={forgetDemo}>
        Try the demo
      </a>
      <button className="link" onClick={onOpen} disabled={loading}>
        Create an account
      </button>
    </div>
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
              Right.co is an AI agent that helps early-stage founders find the co-founder they really
              need. Try the demo: no login, about 5 minutes. You will play Maya, a sample founder.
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
