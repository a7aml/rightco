import { Compass } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import type { Message, ProfileChange } from '../api/conversations'
import { formatFull } from '../time'
import { HandoverNotice } from './HandoverNotice'
import { ThinkingLine } from './ThinkingLine'

const AGENT_NAME = 'Right.co AI'
const NEAR_END_PX = 80

interface BubbleProps {
  role: Message['role']
  /** Who writes on the other side, when it is not the agent. */
  otherName?: string
  children: ReactNode
  hidden?: boolean
  /** The message above is from the same person, so the name is not shown again. */
  follows?: boolean
  /** Moves up into place, for a message that was not there before. */
  rises?: boolean
}

export function MessageBubble(props: BubbleProps) {
  const { role, otherName, children, hidden, follows, rises } = props
  const isOwn = role === 'user'
  const isRightco = !isOwn && otherName === undefined
  const look = [role, isRightco && 'rightco', follows && 'follows', rises && 'rises']
  return (
    <div className={`message ${look.filter(Boolean).join(' ')}`} aria-hidden={hidden}>
      {isRightco && !follows && (
        <span className="badge-icon" aria-hidden="true">
          <Compass />
        </span>
      )}
      <span className={isOwn || follows ? 'sr-only' : 'name'}>
        {isOwn ? 'You' : (otherName ?? AGENT_NAME)}
      </span>
      <div className="bubble">{children}</div>
    </div>
  )
}

interface Props {
  messages: Message[]
  otherName?: string
  hasMore: boolean
  busy: boolean
  thinking: boolean
  partialReply: string
  onLoadOlder: () => void
  showChange?: (change: ProfileChange, isNew: boolean) => ReactNode
}

export function MessageList(props: Props) {
  const { messages, otherName, hasMore, busy, thinking, partialReply, onLoadOlder, showChange } = props
  const list = useRef<HTMLDivElement>(null)
  const isAtEnd = useRef(true)
  const last = messages.at(-1)
  const lastId = last?.id
  // Messages after this one arrived while the list was open.
  const [firstLastId] = useState(lastId)
  const newFrom = messages.findIndex((message) => message.id === firstLastId) + 1
  const isNew = (index: number) => newFrom > 0 && index >= newFrom
  const isOwn = last?.role === 'user'

  useEffect(() => {
    if (isOwn) isAtEnd.current = true
  }, [lastId, isOwn])

  useEffect(() => {
    // Someone reading an earlier message is never pulled away from it.
    if (isAtEnd.current) list.current!.scrollTop = list.current!.scrollHeight
  }, [lastId, thinking, partialReply])

  useEffect(() => {
    // Something new below the list, such as a notice, must not cover the last message.
    const element = list.current!
    const observer = new ResizeObserver(() => {
      if (isAtEnd.current) element.scrollTop = element.scrollHeight
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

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
      {messages.map((message, index) => (
        // The agent's answer already rose into place as the thinking line it replaces.
        <MessageBubble
          key={message.id}
          role={message.role}
          otherName={otherName}
          follows={messages[index - 1]?.role === message.role}
          rises={isNew(index) && (message.role === 'user' || otherName !== undefined)}
        >
          <p>{message.content}</p>
          {message.created_at && (
            <time dateTime={message.created_at}>{formatFull(message.created_at)}</time>
          )}
          {message.handover && message.handover !== 'none' && (
            <HandoverNotice handover={message.handover} />
          )}
          {showChange && message.changes?.map((change) => showChange(change, isNew(index)))}
        </MessageBubble>
      ))}
      {thinking && (
        // Screen readers get the finished message instead of every piece of it.
        <MessageBubble role="agent" hidden={partialReply !== ''} rises>
          {partialReply ? <p>{partialReply}</p> : <ThinkingLine label="Thinking. This takes a few seconds." visible />}
        </MessageBubble>
      )}
    </div>
  )
}
