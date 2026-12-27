import { ArrowLeft } from 'lucide-react'
import { useDirectChat } from '../hooks/useDirectChat'
import { Composer } from './Composer'
import type { Draft } from './Composer'
import { ErrorNotice } from './ErrorNotice'
import { MessageList } from './MessageList'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  connectionId: string
  /** The other co-founder. */
  name: string
  draft: Draft
  onClose: () => void
}

/** A private chat between two co-founders, without the agent. */
export function DirectChat({ connectionId, name, draft, onClose }: Props) {
  const { page, busy, error, send, loadOlder, retry } = useDirectChat(connectionId)

  return (
    <div className="chat">
      <div className="toolbar">
        <h1>Chat with {name}</h1>
        <div className="toolbar-end">
          <button className="tool" onClick={onClose}>
            <ArrowLeft />
            Back to all people
          </button>
        </div>
      </div>
      <div className="chat-body">
        <main>
          {!page && !error && <ThinkingLine label="Opening your chat" />}
          {page?.messages.length === 0 && (
            <p className="muted chat-empty">
              Only you and {name} can read this chat. Say hello, or agree on a time to talk.
            </p>
          )}
          {page && (
            <MessageList
              messages={page.messages}
              otherName={name}
              hasMore={page.has_more}
              busy={busy}
              thinking={false}
              partialReply=""
              onLoadOlder={loadOlder}
            />
          )}
          {error && <ErrorNotice message={error} onRetry={page ? undefined : retry} />}
          {page && <Composer draft={draft} locked={busy} onSend={send} />}
        </main>
      </div>
    </div>
  )
}
