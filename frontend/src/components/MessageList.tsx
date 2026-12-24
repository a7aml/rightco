import { useEffect, useRef } from 'react'
import type { Message } from '../api/conversations'

interface Props {
  messages: Message[]
  hasMore: boolean
  busy: boolean
  thinking: boolean
  partialReply: string
  onLoadOlder: () => void
}

export function MessageList(props: Props) {
  const { messages, hasMore, busy, thinking, partialReply, onLoadOlder } = props
  const end = useRef<HTMLDivElement>(null)
  const lastId = messages.at(-1)?.id

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' })
  }, [lastId, thinking, partialReply])

  return (
    <div className="messages" role="log" aria-label="Conversation">
      {hasMore && (
        <button className="link" onClick={onLoadOlder} disabled={busy}>
          Show earlier messages
        </button>
      )}
      {messages.map((message) => (
        <p key={message.id} className={`message ${message.role}`}>
          <span className="sr-only">{message.role === 'user' ? 'You: ' : 'Rightco: '}</span>
          {message.content}
        </p>
      ))}
      {thinking && partialReply && (
        // Screen readers get the finished message instead of every piece of it.
        <p className="message agent" aria-hidden="true">
          {partialReply}
        </p>
      )}
      {thinking && !partialReply && (
        <p className="message agent typing">
          <span className="sr-only">Rightco is typing</span>
          <i />
          <i />
          <i />
        </p>
      )}
      <div ref={end} />
    </div>
  )
}
