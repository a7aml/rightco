import { History } from 'lucide-react'
import { useState } from 'react'
import { useChats } from '../hooks/useChats'
import { ErrorNotice } from './ErrorNotice'
import { Sheet } from './Sheet'
import { ThinkingLine } from './ThinkingLine'

const DATE = new Intl.DateTimeFormat('en', { day: 'numeric', month: 'long', year: 'numeric' })

interface Props {
  currentId?: string
  onOpen: (chatId: string) => void
}

export function ChatHistory({ currentId, onOpen }: Props) {
  const [isOpen, setIsOpen] = useState(false)

  function open(chatId: string) {
    setIsOpen(false)
    onOpen(chatId)
  }

  return (
    <>
      <button className="tool" onClick={() => setIsOpen(true)}>
        <History />
        Past chats
      </button>
      <Sheet label="Past chats" isOpen={isOpen} onClose={() => setIsOpen(false)}>
        <h2>Past chats</h2>
        {isOpen && <ChatList currentId={currentId} onOpen={open} />}
      </Sheet>
    </>
  )
}

function ChatList({ currentId, onOpen }: Props) {
  const { chats, hasMore, busy, error, loadMore } = useChats()

  return (
    <>
      {chats && (
        <ul className="chats">
          {chats.map(({ id, title, created_at }) => (
            <li key={id}>
              <button
                aria-current={id === currentId ? 'true' : undefined}
                onClick={() => onOpen(id)}
              >
                <span className="chat-title">{title ?? 'New chat'}</span>
                <span className="status">
                  {id === currentId ? 'Current chat' : DATE.format(new Date(created_at))}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {chats?.length === 1 && <p>When you start a new chat, this one stays here to read.</p>}
      {busy && <ThinkingLine label="Loading your chats" />}
      {error && <ErrorNotice message={error} onRetry={loadMore} />}
      {hasMore && !busy && !error && (
        <button className="link" onClick={loadMore}>
          Show older chats
        </button>
      )}
    </>
  )
}
