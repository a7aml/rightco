import { useEffect, useState } from 'react'
import { useCofounders } from '../hooks/useCofounders'
import { useConversation } from '../hooks/useConversation'
import { useProfile } from '../hooks/useProfile'
import type { Page, View } from '../hooks/useView'
import { AppShell } from './AppShell'
import { ChatPage } from './ChatPage'
import type { Draft } from './Composer'
import { ConnectionsPage } from './ConnectionsPage'
import { FindPage } from './FindPage'
import { ProfilePage } from './ProfilePage'
import { ReadyProfile } from './ReadyProfile'

interface Props {
  page: Page
  openView: (view: View) => void
  userName: string
  draft: Draft
}

/** Everything a logged-in user can see. */
export function Workspace({ page, openView, userName, draft }: Props) {
  const chat = useConversation(page === 'chat')
  const cofounders = useCofounders(page)
  const { conversation } = chat
  const [reveal, setReveal] = useState(false)
  const lastReply = conversation?.messages.findLast((message) => message.role === 'agent')
  const profile = useProfile(
    conversation?.id ?? null,
    `${lastReply?.id} ${conversation?.status}`,
  )

  useEffect(() => {
    scrollTo(0, 0)
    // The reveal plays once, right after the chat.
    // oxlint-disable-next-line react/set-state-in-effect
    if (page !== 'profile') setReveal(false)
  }, [page])

  function openProfile() {
    setReveal(true)
    openView('profile')
  }

  function startOver() {
    void chat.startOver()
    openView('chat')
  }

  function renderPage() {
    switch (page) {
      case 'chat':
        return (
          <ChatPage
            chat={chat}
            profile={profile}
            draft={draft}
            onStartOver={startOver}
            onOpenProfile={openProfile}
          />
        )
      case 'profile':
        return conversation?.status === 'completed' ? (
          <ProfilePage state={profile} reveal={reveal} onStartOver={startOver} />
        ) : (
          <main className="page-body">
            <h1>Your profile</h1>
            <ReadyProfile chat={chat} state={profile}>
              {null}
            </ReadyProfile>
          </main>
        )
      case 'find':
        return <FindPage state={cofounders} chat={chat} profile={profile} />
      case 'connections':
        return <ConnectionsPage state={cofounders} />
    }
  }

  return (
    <AppShell page={page} userName={userName}>
      {renderPage()}
    </AppShell>
  )
}
