import { useEffect, useState } from 'react'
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
import { FindPage } from './FindPage'
import { ProfilePage } from './ProfilePage'

interface Props {
  page: Page
  /** The chat or person that is open on the page. */
  openId: string | null
  openView: (view: View) => void
  userName: string
  drafts: Drafts
}

/** Everything a logged-in user can see. */
export function Workspace({ page, openId, openView, userName, drafts }: Props) {
  const chat = useConversation(page === 'chat')
  const cofounders = useCofounders(page)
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
    }
  }

  return (
    <AppShell page={page} userName={userName} unread={directChats.unread}>
      {renderPage()}
    </AppShell>
  )
}
