import { PanelRightClose, PanelRightOpen, SquarePen } from 'lucide-react'
import { useState } from 'react'
import type { ProfileChange as Change } from '../api/conversations'
import { findTopic } from '../api/profile'
import type { ConversationState } from '../hooks/useConversation'
import { WIDE, useMedia } from '../hooks/useMedia'
import type { ProfileState } from '../hooks/useProfile'
import { useStoredChoice } from '../hooks/useStoredChoice'
import { ChatHistory } from './ChatHistory'
import { ChatThread } from './ChatThread'
import type { Draft } from './Composer'
import { EndNotice } from './EndNotice'
import { PanelDialog } from './PanelDialog'
import { PastChat } from './PastChat'
import { ProfileChange } from './ProfileChange'
import { UnderstandingPanel } from './UnderstandingPanel'

interface Props {
  chat: ConversationState
  profile: ProfileState
  draft: Draft
  onOpenProfile: () => void
}

export function ChatPage({ chat, profile: state, draft, onOpenProfile }: Props) {
  const isWide = useMedia(WIDE)
  const [panel, choosePanel] = useStoredChoice('panel')
  const [pastId, setPastId] = useState<string | null>(null)
  // A new key puts the user back in the message box, even when the empty chat is used again.
  const [turn, setTurn] = useState(0)
  const { conversation, busy } = chat
  const { profile } = state
  const status = conversation?.status
  const showPanel = isWide && panel !== 'hidden'

  async function startNew() {
    setPastId(null)
    await chat.startNew()
    setTurn((now) => now + 1)
  }

  function showChange(change: Change, isNew: boolean) {
    const isCurrent = profile && findTopic(profile, change.topic)?.summary === change.summary
    return (
      <ProfileChange
        key={change.id}
        change={change}
        isNew={isNew}
        onUndo={isCurrent ? () => chat.undo(change.id).finally(state.retry) : undefined}
      />
    )
  }

  return (
    <div className="chat">
      <h1 className="sr-only">Rightco AI</h1>
      <div className="toolbar">
        <ChatHistory
          currentId={conversation?.id}
          onOpen={(id) => setPastId(id === conversation?.id ? null : id)}
        />
        <button className="tool" onClick={startNew} disabled={busy || !conversation}>
          <SquarePen />
          New chat
        </button>
        <div className="toolbar-end">
          {status === 'active' && !pastId && (
            <button className="tool" onClick={chat.stop} disabled={busy}>
              Stop here
            </button>
          )}
          {conversation && !isWide && <PanelDialog {...state} />}
          {conversation && isWide && (
            <button
              className="tool"
              onClick={() => choosePanel(showPanel ? 'hidden' : 'shown')}
            >
              {showPanel ? <PanelRightClose /> : <PanelRightOpen />}
              {showPanel ? 'Hide' : 'What I understand'}
            </button>
          )}
        </div>
      </div>
      <div className="chat-body">
        {pastId ? (
          <PastChat key={pastId} chatId={pastId} onClose={() => setPastId(null)} />
        ) : (
          <ChatThread key={turn} chat={chat} draft={draft} showChange={showChange}>
            {status === 'stopped' && !busy && <EndNotice />}
            {status === 'completed' && profile && !profile.confirmed && (
              <div className="notice">
                <p>Your profile is ready. Read it, then confirm it.</p>
                <button className="link" onClick={onOpenProfile}>
                  See your profile
                </button>
              </div>
            )}
          </ChatThread>
        )}
        {conversation && showPanel && (
          <aside className="on-pale" aria-label="What I understand about you">
            <UnderstandingPanel {...state} />
          </aside>
        )}
      </div>
    </div>
  )
}
