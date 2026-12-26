import type { ConversationState } from '../hooks/useConversation'
import type { ProfileState } from '../hooks/useProfile'
import { useWideScreen } from '../hooks/useWideScreen'
import { AccountLinks } from './AccountLinks'
import { ChatThread } from './ChatThread'
import type { Draft } from './Composer'
import { EndNotice } from './EndNotice'
import { Headline } from './Headline'
import { PanelDialog } from './PanelDialog'
import { UnderstandingPanel } from './UnderstandingPanel'

interface Props {
  chat: ConversationState
  profile: ProfileState
  draft: Draft
  onStartOver: () => void
  onOpenProfile: () => void
}

export function ChatPage({ chat, profile, draft, onStartOver, onOpenProfile }: Props) {
  const isWide = useWideScreen()
  const { conversation, busy } = chat
  const status = conversation?.status

  return (
    <div className="chat">
      <header className="on-navy">
        <Headline />
        {conversation && !isWide && <PanelDialog {...profile} />}
        <div className="account">
          {status === 'active' && (
            <button className="link" onClick={chat.stop} disabled={busy}>
              Stop here
            </button>
          )}
          <AccountLinks />
        </div>
      </header>
      <div className="chat-body">
        <ChatThread chat={chat} draft={draft}>
          {status === 'stopped' && !busy && <EndNotice onStartOver={onStartOver} />}
          {status === 'completed' && (
            <div className="finish">
              <button className="primary" onClick={onOpenProfile}>
                See your profile
              </button>
            </div>
          )}
        </ChatThread>
        {conversation && isWide && (
          <aside className="on-pale" aria-label="What I understand about you">
            <UnderstandingPanel {...profile} />
          </aside>
        )}
      </div>
    </div>
  )
}
