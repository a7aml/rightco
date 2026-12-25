import { useState } from 'react'
import type { ConversationState } from '../hooks/useConversation'
import type { ProfileState } from '../hooks/useProfile'
import { useWideScreen } from '../hooks/useWideScreen'
import { AccountLinks } from './AccountLinks'
import { Composer } from './Composer'
import type { Draft } from './Composer'
import { EndNotice } from './EndNotice'
import { ErrorNotice } from './ErrorNotice'
import { Headline } from './Headline'
import { MessageList } from './MessageList'
import { PanelDialog } from './PanelDialog'
import { ThinkingLine } from './ThinkingLine'
import { UnderstandingPanel } from './UnderstandingPanel'
import { VoiceMode } from './VoiceMode'

interface Props {
  chat: ConversationState
  profile: ProfileState
  draft: Draft
  onStartOver: () => void
  onOpenProfile: () => void
}

export function ChatPage({ chat, profile, draft, onStartOver, onOpenProfile }: Props) {
  const isWide = useWideScreen()
  const [voiceOpen, setVoiceOpen] = useState(false)
  const { conversation, busy, waiting, error, partialReply } = chat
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
        <main>
          {busy && !conversation && <ThinkingLine label="Opening your conversation" />}
          {conversation && (
            <MessageList
              messages={conversation.messages}
              hasMore={conversation.has_more}
              busy={busy}
              thinking={busy && waiting}
              partialReply={partialReply}
              onLoadOlder={chat.loadOlder}
            />
          )}
          {error && (
            <ErrorNotice
              message={error}
              onRetry={waiting || !conversation ? chat.retry : undefined}
            />
          )}
          {status === 'stopped' && !busy && <EndNotice onStartOver={onStartOver} />}
          {status === 'completed' && (
            <div className="finish">
              <button className="primary" onClick={onOpenProfile}>
                See your profile
              </button>
            </div>
          )}
          {conversation && status !== 'completed' && (
            <Composer
              draft={draft}
              locked={busy || waiting}
              savingNotes={partialReply !== ''}
              onSend={chat.send}
              onOpenVoice={() => setVoiceOpen(true)}
            />
          )}
        </main>
        {conversation && isWide && (
          <aside className="on-pale" aria-label="What I understand about you">
            <UnderstandingPanel {...profile} />
          </aside>
        )}
      </div>
      {voiceOpen && <VoiceMode chat={chat} draft={draft} onClose={() => setVoiceOpen(false)} />}
    </div>
  )
}
