import { useState } from 'react'
import type { ReactNode } from 'react'
import type { Cofounders } from '../api/cofounders'
import type { CofoundersState } from '../hooks/useCofounders'
import type { Drafts } from '../hooks/useDrafts'
import { DirectChat } from './DirectChat'
import { ErrorNotice } from './ErrorNotice'
import { InterviewPage } from './InterviewPage'
import { PersonOverview } from './PersonOverview'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  title: string
  state: CofoundersState
  drafts: Drafts
  /** The list of people. `open` shows one of them, and `openChat` the chat with them. */
  children: (
    data: Cofounders,
    open: (personId: string) => void,
    openChat: (personId: string) => void,
  ) => ReactNode
}

/** A page with a list of people, where one person, their interview or their chat can be opened. */
export function CofoundersPage({ title, state, drafts, children }: Props) {
  const { data, error } = state
  const [openId, setOpenId] = useState<string | null>(null)
  const [screen, setScreen] = useState<'person' | 'interview' | 'chat'>('person')
  const interview = data?.connections.find((c) => c.person.id === openId && c.interview_id)
  const cofounder = data?.connections.find((connection) => connection.status === 'accepted')

  function open(personId: string | null, next: typeof screen = 'person') {
    setOpenId(personId)
    setScreen(next)
    scrollTo(0, 0)
  }

  const openChat = (personId: string) => open(personId, 'chat')

  function closeInterview() {
    setScreen('person')
    void state.reload()
  }

  // The interview opens as soon as the accepted request comes back with its id.
  if (screen === 'interview' && interview?.interview_id) {
    return (
      <InterviewPage
        interviewId={interview.interview_id}
        name={interview.person.name}
        draft={drafts.message(`interview ${interview.interview_id}`)}
        onClose={closeInterview}
      />
    )
  }
  if (screen === 'chat' && cofounder?.person.id === openId) {
    return (
      <DirectChat
        connectionId={cofounder.id}
        name={cofounder.person.name}
        draft={drafts.message(`cofounder ${cofounder.id}`)}
        onClose={() => open(null)}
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
          onOpenInterview={() => setScreen('interview')}
          onOpenChat={() => openChat(openId)}
        />
      )}
      {data && !openId && children(data, open, openChat)}
    </main>
  )
}
