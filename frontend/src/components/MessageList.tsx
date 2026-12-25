import { useEffect, useRef } from 'react'
import type { Message } from '../api/conversations'
import { ThinkingLine } from './ThinkingLine'

const NAMES = { user: 'You', agent: 'Rightco' }
const NEAR_END_PX = 80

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
  const list = useRef<HTMLDivElement>(null)
  const isAtEnd = useRef(true)
  const last = messages.at(-1)
  const lastId = last?.id
  const isOwn = last?.role === 'user'

  useEffect(() => {
    if (isOwn) isAtEnd.current = true
  }, [lastId, isOwn])

  useEffect(() => {
    // Someone reading an earlier message is never pulled away from it.
    if (isAtEnd.current) list.current!.scrollTop = list.current!.scrollHeight
  }, [lastId, thinking, partialReply])

  function handleScroll() {
    const { scrollHeight, scrollTop, clientHeight } = list.current!
    isAtEnd.current = scrollHeight - scrollTop - clientHeight < NEAR_END_PX
  }

  return (
    <div
      ref={list}
      className="messages"
      role="log"
      aria-label="Conversation"
      tabIndex={0}
      onScroll={handleScroll}
    >
      {hasMore && (
        <button className="link" onClick={onLoadOlder} disabled={busy}>
          Show earlier messages
        </button>
      )}
      {messages.map((message) => (
        <div key={message.id} className="message">
          <span className="name">{NAMES[message.role]}</span>
          <p>{message.content}</p>
        </div>
      ))}
      {thinking && (
        // Screen readers get the finished message instead of every piece of it.
        <div className="message" aria-hidden={partialReply !== ''}>
          <span className="name">{NAMES.agent}</span>
          {partialReply ? <p>{partialReply}</p> : <ThinkingLine label="is thinking" />}
        </div>
      )}
    </div>
  )
}
