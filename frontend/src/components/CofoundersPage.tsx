import { useState } from 'react'
import type { ReactNode } from 'react'
import type { Cofounders } from '../api/cofounders'
import type { CofoundersState } from '../hooks/useCofounders'
import type { Drafts } from '../hooks/useDrafts'
import { ErrorNotice } from './ErrorNotice'
import { InterviewPage } from './InterviewPage'
import { PersonOverview } from './PersonOverview'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  title: string
  state: CofoundersState
  drafts: Drafts
  /** The list of people. `open` shows one of them. */
  children: (data: Cofounders, open: (personId: string) => void) => ReactNode
}

/** A page with a list of people, where one person or their interview can be opened. */
export function CofoundersPage({ title, state, drafts, children }: Props) {
  const { data, error } = state
  const [openId, setOpenId] = useState<string | null>(null)
  const [inInterview, setInInterview] = useState(false)
  const interview = data?.connections.find((c) => c.person.id === openId && c.interview_id)
  const cofounder = data?.connections.find((connection) => connection.status === 'accepted')

  function open(personId: string | null) {
    setOpenId(personId)
    scrollTo(0, 0)
  }

  function closeInterview() {
    setInInterview(false)
    void state.reload()
  }

  // The interview opens as soon as the accepted request comes back with its id.
  if (inInterview && interview?.interview_id) {
    return (
      <InterviewPage
        interviewId={interview.interview_id}
        name={interview.person.name}
        draft={drafts.message(`interview ${interview.interview_id}`)}
        onClose={closeInterview}
      />
    )
  }
  return (
    <main className="page-body cofounders">
      <h1 className={openId ? 'sr-only' : undefined}>{title}</h1>
      {error && <ErrorNotice message={error} onRetry={data ? undefined : state.reload} />}
      {!data && !error && <ThinkingLine label="Loading co-founders" />}
      {data && openId && (
        <PersonOverview
          // A connection that was just accepted opens more of the profile.
          key={`${openId} ${cofounder?.id}`}
          personId={openId}
          state={state}
          onClose={() => open(null)}
          onOpenInterview={() => setInInterview(true)}
        />
      )}
      {data && !openId && children(data, open)}
    </main>
  )
}
