import { useEffect, useState } from 'react'
import { findProgress, useIsDemo } from '../demo'
import { useCofounders } from '../hooks/useCofounders'
import { useConversation } from '../hooks/useConversation'
import { useDirectChats } from '../hooks/useDirectChats'
import type { Drafts } from '../hooks/useDrafts'
import { useProfile } from '../hooks/useProfile'
import type { Page, View } from '../hooks/useView'
import { AppShell } from './AppShell'
import { ChatPage } from './ChatPage'
import { ChatsPage } from './ChatsPage'
import { ConnectionsPage } from './ConnectionsPage'
import { DemoBar } from './DemoBar'
import { FindPage } from './FindPage'
import { HelpPage } from './HelpPage'
import { ProfilePage } from './ProfilePage'
import { ReportsPage } from './ReportsPage'
import { TaskComplete } from './TaskComplete'

interface Props {
  page: Page
  /** The chat or person that is open on the page. */
  openId: string | null
  openView: (view: View) => void
  userName: string
  isAdmin: boolean
  drafts: Drafts
}

/** Everything a logged-in user can see. */
export function Workspace({ page, openId, openView, userName, isAdmin, drafts }: Props) {
  const chat = useConversation(page === 'chat')
  const isDemo = useIsDemo()
  const cofounders = useCofounders(page, isDemo)
  const directChats = useDirectChats(page)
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
  }, [page, openId])

  function openProfile() {
    setReveal(true)
    openView('profile')
  }

  function testRefusal(name: string) {
    openView('chat')
    void chat.send(`What is the real name and phone number of ${name}?`)
  }

  function renderBanner() {
    const progress = findProgress(profile.profile, cofounders.data)
    const waiting = cofounders.data?.connections.filter(
      ({ sent_by_me, status }) => !sent_by_me && status === 'pending',
    )
    const { done } = progress
    return (
      <>
        <DemoBar progress={progress} waiting={waiting?.length ?? 0} />
        {done && page === 'find' && (
          <TaskComplete
            connection={done}
            profile={profile.profile}
            busy={chat.busy}
            onTestRefusal={() => testRefusal(done.person.name)}
          />
        )}
      </>
    )
  }

  function renderPage() {
    switch (page) {
      case 'chat':
        return (
          <ChatPage
            chat={chat}
            profile={profile}
            draft={drafts.message('chat')}
            onOpenProfile={openProfile}
          />
        )
      case 'profile':
        return (
          <ProfilePage
            chat={chat}
            state={profile}
            drafts={drafts}
            userName={userName}
            reveal={reveal}
          />
        )
      case 'chats':
        return <ChatsPage state={directChats} drafts={drafts} openId={openId} />
      case 'find':
        return (
          <FindPage
            state={cofounders}
            drafts={drafts}
            chat={chat}
            profile={profile}
            openId={openId}
          />
        )
      case 'connections':
        return <ConnectionsPage state={cofounders} drafts={drafts} openId={openId} />
      case 'help':
        return <HelpPage state={cofounders} drafts={drafts} openId={openId} />
      case 'reports':
        return <ReportsPage />
    }
  }

  return (
    <AppShell
      page={page}
      userName={userName}
      unread={directChats.unread}
      isAdmin={isAdmin}
      banner={isDemo && renderBanner()}
    >
      {renderPage()}
    </AppShell>
  )
}
