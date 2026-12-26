import { useState } from 'react'
import { useCofounders } from '../hooks/useCofounders'
import { AccountLinks } from './AccountLinks'
import { ConnectionList } from './ConnectionList'
import { ErrorNotice } from './ErrorNotice'
import { Headline } from './Headline'
import { PersonOverview } from './PersonOverview'
import { SuggestionList } from './SuggestionList'
import { ThinkingLine } from './ThinkingLine'

export function CofoundersPage({ onOpenProfile }: { onOpenProfile: () => void }) {
  const state = useCofounders()
  const { data, busy, error } = state
  const [openId, setOpenId] = useState<string | null>(null)
  const cofounder = data?.connections.find((connection) => connection.status === 'accepted')

  function open(personId: string | null) {
    setOpenId(personId)
    scrollTo(0, 0)
  }

  return (
    <div className="profile cofounders">
      <header className="on-navy">
        <Headline />
        <AccountLinks />
      </header>
      <main aria-label="Co-founders">
        {error && <ErrorNotice message={error} onRetry={data ? undefined : state.reload} />}
        {!data && !error && <ThinkingLine label="Loading co-founders" />}
        {data && openId && (
          <PersonOverview
            // A connection that was just accepted opens more of the profile.
            key={`${openId} ${cofounder?.id}`}
            personId={openId}
            state={state}
            onClose={() => open(null)}
          />
        )}
        {data && !openId && (
          <>
            {cofounder && (
              <h2 className="together">
                <mark>You and {cofounder.person.name} are co-founders.</mark>
              </h2>
            )}
            <ConnectionList connections={data.connections} onOpen={open} />
            {!cofounder && (
              <SuggestionList
                suggestions={data.suggestions}
                searching={busy === 'search'}
                disabled={busy !== null}
                onSearch={state.search}
                onOpen={open}
              />
            )}
            <button className="link" onClick={onOpenProfile}>
              Back to your profile
            </button>
          </>
        )}
      </main>
    </div>
  )
}
