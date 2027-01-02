import { PanelRightClose, PanelRightOpen, RotateCcw, SquarePen } from 'lucide-react'
import { useState } from 'react'
import type { ProfileChange as Change } from '../api/conversations'
import { countFilled, findTopic } from '../api/profile'
import type { ConversationState } from '../hooks/useConversation'
import { useIsDemo } from '../demo'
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

const EXAMPLE =
  'I have an idea: a stock app for small cafes. I built a first version alone, and 14 cafes tested it. Nobody pays yet. I think I need a second developer.'

interface Props {
  chat: ConversationState
  profile: ProfileState
  draft: Draft
  onOpenProfile: () => void
}

export function ChatPage({ chat, profile: state, draft, onOpenProfile }: Props) {
  const isWide = useMedia(WIDE)
  const isDemo = useIsDemo()
  const [panel, choosePanel] = useStoredChoice('panel')
  const [pastId, setPastId] = useState<string | null>(null)
  // A new key puts the user back in the message box, even when the empty chat is used again.
  const [turn, setTurn] = useState(0)
  const [askingToStartOver, setAskingToStartOver] = useState(false)
  const { conversation, busy } = chat
  const { profile } = state
  const status = conversation?.status
  const hasProfile = profile !== null && countFilled(profile) > 0
  const isFirstMessage = conversation?.messages.length === 1 && profile !== null && !hasProfile
  const showPanel = isWide && panel !== 'hidden'

  async function startNew(startOver: boolean) {
    setPastId(null)
    setAskingToStartOver(false)
    await chat.startNew(startOver)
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
      <h1 className="sr-only">Right.co AI</h1>
      <div className="toolbar">
        <ChatHistory
          currentId={conversation?.id}
          onOpen={(id) => setPastId(id === conversation?.id ? null : id)}
        />
        {/* The demo has one chat, and its own button to start again. */}
        {!isDemo && (
          <button className="tool" onClick={() => startNew(false)} disabled={busy || !conversation}>
            <SquarePen />
            New chat
          </button>
        )}
        {hasProfile && !pastId && !isDemo && (
          <button className="tool" onClick={() => setAskingToStartOver(true)} disabled={busy}>
            <RotateCcw />
            New idea
          </button>
        )}
        <div className="toolbar-end">
          {status === 'active' && !pastId && !isDemo && (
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
            {isFirstMessage && !draft.text && !isDemo && (
              <div className="notice">
                <p>Just trying Right.co? Start with a Sample message and change it as you like.</p>
                <button className="link" onClick={() => draft.setText(() => EXAMPLE)}>
                  Use the Sample message
                </button>
              </div>
            )}
            {askingToStartOver && (
              <div className="notice">
                <p>
                  Start again with a new idea? Your matches are cleared. This chat stays in Past chats,
                  and your connections stay open.
                </p>
                <button className="link" onClick={() => startNew(true)}>
                  Start again
                </button>
                <button className="link" onClick={() => setAskingToStartOver(false)}>
                  Cancel
                </button>
              </div>
            )}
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
