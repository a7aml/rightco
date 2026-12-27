import type { DirectChatSummary } from '../api/directMessages'
import { formatShort } from '../time'
import { Avatar } from './Avatar'

interface Props {
  chats: DirectChatSummary[]
  openId: string | undefined
}

export function ChatList({ chats, openId }: Props) {
  return (
    <ul className="chat-rows">
      {chats.map(({ connection_id, person, last_message, unread }) => (
        <li key={connection_id}>
          <a
            href={`#chats/${connection_id}`}
            aria-current={connection_id === openId ? 'true' : undefined}
          >
            <Avatar name={person.name} />
            <span className="chat-name">{person.name}</span>
            {last_message && (
              <time dateTime={last_message.created_at}>
                {formatShort(last_message.created_at)}
              </time>
            )}
            <span className="chat-last">
              {last_message?.is_mine && 'You: '}
              {last_message?.content ?? 'No messages yet'}
            </span>
            {unread > 0 && (
              <span className="count">
                {unread} <span className="sr-only">unread</span>
              </span>
            )}
          </a>
        </li>
      ))}
    </ul>
  )
}
