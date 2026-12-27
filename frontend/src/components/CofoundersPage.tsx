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
  page: 'find' | 'connections'
  title: string
  state: CofoundersState
  drafts: Drafts
  /** The person whose details are open, from the URL. */
  openId: string | null
  /** The list of people. */
  children: (data: Cofounders, openInterview: (personId: string) => void) => ReactNode
}

/** A page with a list of people, where one person or an interview can be opened. */
export function CofoundersPage({ page, title, state, drafts, openId, children }: Props) {
  const { data, error } = state
  const [interviewWith, setInterviewWith] = useState<string | null>(null)
  const interview = data?.connections.find((c) => c.person.id === interviewWith && c.interview_id)
  const cofounder = data?.connections.find((connection) => connection.status === 'accepted')

  function openInterview(personId: string) {
    setInterviewWith(personId)
    location.hash = `#${page}/${personId}`
  }

  function closeInterview() {
    setInterviewWith(null)
    void state.reload()
  }

  // The interview opens as soon as the accepted request comes back with its id.
  if (interviewWith === openId && interview?.interview_id) {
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
          listHref={`#${page}`}
          onOpenInterview={() => openInterview(openId)}
        />
      )}
      {data && !openId && children(data, openInterview)}
    </main>
  )
}
