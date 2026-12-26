import { useConversation } from '../hooks/useConversation'
import { ErrorNotice } from './ErrorNotice'
import { MessageList } from './MessageList'
import { ProfileChange } from './ProfileChange'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  chatId: string
  onClose: () => void
}

/** An older chat. It can only be read, so there is never more than one current profile. */
export function PastChat({ chatId, onClose }: Props) {
  const { conversation, busy, error, loadOlder, retry } = useConversation(false, chatId)

  return (
    <main>
      {!conversation && busy && <ThinkingLine label="Opening this chat" />}
      {conversation && (
        <MessageList
          messages={conversation.messages}
          hasMore={conversation.has_more}
          busy={busy}
          thinking={false}
          partialReply=""
          onLoadOlder={loadOlder}
          showChange={(change) => <ProfileChange key={change.id} change={change} />}
        />
      )}
      {error && <ErrorNotice message={error} onRetry={conversation ? undefined : retry} />}
      <div className="notice">
        <p>This is an older chat, so you can only read it.</p>
        <button className="primary" onClick={onClose}>
          Back to your current chat
        </button>
      </div>
    </main>
  )
}
