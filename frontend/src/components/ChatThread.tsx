import { useState } from 'react'
import type { ReactNode } from 'react'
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
  /** What to show once the conversation has stopped or finished. */
  children: ReactNode
}

/** The messages and the ways to answer, by typing or talking. */
export function ChatThread({ chat, draft, children }: Props) {
  const [voiceOpen, setVoiceOpen] = useState(false)
  const { conversation, busy, waiting, error, partialReply } = chat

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
          />
        )}
        {error && (
          <ErrorNotice message={error} onRetry={waiting || !conversation ? chat.retry : undefined} />
        )}
        {children}
        {conversation && conversation.status !== 'completed' && (
          <Composer
            draft={draft}
            locked={busy || waiting}
            savingNotes={partialReply !== ''}
            onSend={chat.send}
            onOpenVoice={() => setVoiceOpen(true)}
          />
        )}
      </main>
      {voiceOpen && <VoiceMode chat={chat} draft={draft} onClose={() => setVoiceOpen(false)} />}
    </>
  )
}
