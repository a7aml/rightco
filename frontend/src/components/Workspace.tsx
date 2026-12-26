import { useState } from 'react'
import { useConversation } from '../hooks/useConversation'
import { useProfile } from '../hooks/useProfile'
import type { View } from '../hooks/useView'
import { AccountLinks } from './AccountLinks'
import { ChatPage } from './ChatPage'
import { CofoundersPage } from './CofoundersPage'
import type { Draft } from './Composer'
import { ErrorNotice } from './ErrorNotice'
import { HomePage } from './HomePage'
import { ProfilePage } from './ProfilePage'

interface Props {
  view: View
  openView: (view: View) => void
  draft: Draft
}

/** Everything a logged-in user can see. */
export function Workspace({ view, openView, draft }: Props) {
  const isInside = view === 'chat' || view === 'profile'
  const chat = useConversation(isInside)
  const { conversation, busy } = chat
  const [reveal, setReveal] = useState(false)
  const lastReply = conversation?.messages.findLast((message) => message.role === 'agent')
  const profile = useProfile(
    isInside && conversation ? conversation.id : null,
    `${lastReply?.id} ${conversation?.status}`,
  )
  const isFinished = conversation?.status === 'completed'

  function openFromHome() {
    setReveal(false)
    openView(isFinished ? 'profile' : 'chat')
  }

  function openProfile() {
    setReveal(true)
    openView('profile')
  }

  function startOver() {
    void chat.startOver()
    openView('chat')
  }

  if (view === 'cofounders') return <CofoundersPage onOpenProfile={() => openView('profile')} />
  if (!isInside) {
    const label = conversation ? 'Continue' : 'Start talking'
    return (
      <HomePage
        buttonLabel={isFinished ? 'See your profile' : label}
        loading={busy && !conversation}
        onOpen={openFromHome}
        account={<AccountLinks everywhere />}
        notice={chat.error && <ErrorNotice message={chat.error} onRetry={chat.retry} />}
      />
    )
  }
  if (view === 'profile' && isFinished) {
    return (
      <ProfilePage
        state={profile}
        reveal={reveal}
        onStartOver={startOver}
        onSearch={() => openView('cofounders')}
      />
    )
  }
  return (
    <ChatPage
      chat={chat}
      profile={profile}
      draft={draft}
      onStartOver={startOver}
      onOpenProfile={openProfile}
    />
  )
}
