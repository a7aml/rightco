import { useState } from 'react'
import type { ReactNode } from 'react'
import type { ProfileChange } from '../api/conversations'
import type { ConversationState } from '../hooks/useConversation'
import { Composer } from './Composer'
import type { Draft } from './Composer'
import { ErrorNotice } from './ErrorNotice'
import { MessageList } from './MessageList'
import { ThinkingLine } from './ThinkingLine'
import { VoiceMode } from './VoiceMode'

interface Props {
  chat: ConversationState
  draft: Draft
  /** Nothing more can be said, as after an interview. */
  ended?: boolean
  showChange?: (change: ProfileChange, isNew: boolean) => ReactNode
  /** What to show below the messages once the conversation has stopped or finished. */
  children: ReactNode
}

/** The messages and the ways to answer, by typing or talking. */
export function ChatThread({ chat, draft, ended = false, showChange, children }: Props) {
  const [voiceOpen, setVoiceOpen] = useState(false)
  const { conversation, busy, waiting, error, partialReply } = chat
  const readyAnswer = conversation?.messages.at(-1)?.suggested_answer

  return (
    <>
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
            showChange={showChange}
          />
        )}
        {error && (
          <ErrorNotice message={error} onRetry={waiting || !conversation ? chat.retry : undefined} />
        )}
        {children}
        {readyAnswer && !busy && !ended && !draft.text && (
          <div className="notice">
            <p>You play Maya. Use the ready answer, or write your own.</p>
            <button className="primary" onClick={() => draft.setText(() => readyAnswer)}>
              Use Maya’s answer
            </button>
          </div>
        )}
        {conversation && !ended && (
          <Composer
            draft={draft}
            locked={busy || waiting}
            savingNotes={partialReply !== ''}
            onSend={chat.send}
            onOpenVoice={() => setVoiceOpen(true)}
          />
        )}
      </main>
      {voiceOpen && (
        <VoiceMode chat={chat} draft={draft} ended={ended} onClose={() => setVoiceOpen(false)} />
      )}
    </>
  )
}
