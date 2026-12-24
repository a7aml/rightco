import { useEffect, useRef } from 'react'
import type { Message } from '../api/conversations'

interface Props {
  messages: Message[]
  hasMore: boolean
  busy: boolean
  thinking: boolean
  onLoadOlder: () => void
}

export function MessageList({ messages, hasMore, busy, thinking, onLoadOlder }: Props) {
  const end = useRef<HTMLDivElement>(null)
  const lastId = messages.at(-1)?.id

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' })
  }, [lastId, thinking])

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
      {thinking && (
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
