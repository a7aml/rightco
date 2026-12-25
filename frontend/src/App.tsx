import { useState } from 'react'
import { ChatPage } from './components/ChatPage'
import { HomePage } from './components/HomePage'
import { ProfilePage } from './components/ProfilePage'
import { useConversation } from './hooks/useConversation'
import { useProfile } from './hooks/useProfile'
import { useView } from './hooks/useView'

export default function App() {
  const { view, openView } = useView()
  const chat = useConversation(view !== 'home')
  const { conversation, savedId, busy } = chat
  const [reveal, setReveal] = useState(false)
  const lastReply = conversation?.messages.findLast((message) => message.role === 'agent')
  const profile = useProfile(
    view !== 'home' && conversation ? conversation.id : null,
    `${lastReply?.id} ${conversation?.status}`,
  )
  const isFinished = conversation?.status === 'completed'

  function openFromHome() {
    if (!savedId && !busy) void chat.start()
    setReveal(false)
    openView(isFinished ? 'profile' : 'chat')
  }

  function openProfile() {
    setReveal(true)
    openView('profile')
  }

  function startOver() {
    chat.leave()
    openView('home')
  }

  const hasChat = savedId !== null || busy || chat.error !== null
  if (view === 'home' || !hasChat) {
    const label = savedId ? 'Continue' : 'Start talking'
    return <HomePage buttonLabel={isFinished ? 'See your profile' : label} onOpen={openFromHome} />
  }
  if (view === 'profile' && isFinished) {
    return <ProfilePage state={profile} reveal={reveal} onStartOver={startOver} />
  }
  return (
    <ChatPage
      chat={chat}
      profile={profile}
      onStartOver={startOver}
      onOpenProfile={openProfile}
    />
  )
}
