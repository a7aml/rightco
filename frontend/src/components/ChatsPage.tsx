import type { DirectChatsState } from '../hooks/useDirectChats'
import type { Drafts } from '../hooks/useDrafts'
import { TABLET, useMedia } from '../hooks/useMedia'
import { ChatList } from './ChatList'
import { DirectChat } from './DirectChat'
import { ErrorNotice } from './ErrorNotice'
import { Missing } from './Missing'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  state: DirectChatsState
  drafts: Drafts
  /** The connection whose chat is open, from the URL. */
  openId: string | null
}

/** The user's conversations with people who also said yes. */
export function ChatsPage({ state, drafts, openId }: Props) {
  const isTablet = useMedia(TABLET)
  const { chats, isCurrent, error, reload } = state
  // With room for both, the newest chat is open from the start.
  const shownId = openId ?? (isTablet ? chats?.[0]?.connection_id : undefined)
  const open = chats?.find((chat) => chat.connection_id === shownId)

  if (!chats || (openId && !open && !isCurrent)) {
    return (
      <main className="page-body">
        <h1>Chats</h1>
        {error ? (
          <ErrorNotice message={error} onRetry={reload} />
        ) : (
          <ThinkingLine label="Loading your chats" />
        )}
      </main>
    )
  }
  if (openId && !open) {
    return (
      <main className="page-body">
        <h1>Chats</h1>
        <Missing href="#chats" action="See all chats" title="We could not find this chat">
          It may belong to another account, or the link may be wrong.
        </Missing>
      </main>
    )
  }
  if (chats.length === 0) {
    return (
      <main className="page-body">
        <h1>Chats</h1>
        <Missing href="#find" action="Find a co-founder" title="No chats yet">
          When you and another founder both say yes, you can write to each other here.
        </Missing>
      </main>
    )
  }
  return (
    <main className={`chats-page ${openId ? 'chat-open' : ''}`}>
      <div className="chats-list">
        <h1>Chats</h1>
        <ChatList chats={chats} openId={shownId} />
      </div>
      {open && (
        <DirectChat
          key={open.connection_id}
          connectionId={open.connection_id}
          person={open.person}
          draft={drafts.message(`cofounder ${open.connection_id}`)}
          onChange={reload}
        />
      )}
    </main>
  )
}
