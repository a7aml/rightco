import { ArrowLeft, Flag } from 'lucide-react'
import { useEffect } from 'react'
import { firstName } from '../api/cofounders'
import type { Person } from '../api/cofounders'
import { markRead } from '../api/directMessages'
import { useDirectChat } from '../hooks/useDirectChat'
import { Avatar } from './Avatar'
import { Composer } from './Composer'
import type { Draft } from './Composer'
import { ErrorNotice } from './ErrorNotice'
import { MessageList } from './MessageList'
import { PersonName } from './PersonName'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  connectionId: string
  /** The other co-founder. */
  person: Person
  draft: Draft
  /** The last message or what is unread has changed. */
  onChange: () => void
}

/** A private chat between two co-founders, without Rightco AI. */
export function DirectChat({ connectionId, person, draft, onChange }: Props) {
  const { page, busy, error, sendFailed, send, loadOlder, retry } = useDirectChat(connectionId)
  const last = page?.messages.at(-1)
  const lastId = last?.id
  const isTheirs = last?.role === 'agent'

  useEffect(() => {
    if (!lastId) return
    const seen = isTheirs ? markRead(connectionId, lastId) : Promise.resolve()
    // When this fails, the count stays, and the next message tries again.
    seen.then(onChange, () => {})
  }, [connectionId, lastId, isTheirs, onChange])

  return (
    <section className="direct" aria-label={`Chat with ${person.name}`}>
      <header className="direct-head">
        <a className="icon-button phone-only" href="#chats" aria-label="Back to all chats">
          <ArrowLeft />
        </a>
        <Avatar name={person.name} />
        <h2>
          <PersonName person={person} />
        </h2>
        <a className="link" href={`#connections/${person.id}`}>
          See details
        </a>
        <a
          className="icon-button"
          href={`#help/${person.id}`}
          aria-label={`Report a problem with ${person.name}`}
          title="Report a problem"
        >
          <Flag />
        </a>
      </header>
      {!page && !error && <ThinkingLine label="Opening your chat" />}
      {page?.messages.length === 0 && (
        <div className="direct-empty">
          <p>Say hello to {firstName(person.name)}</p>
          <p className="muted small">
            Only you and {firstName(person.name)} can read this chat.
          </p>
        </div>
      )}
      {page && (
        <MessageList
          messages={page.messages}
          otherName={person.name}
          hasMore={page.has_more}
          busy={busy}
          thinking={false}
          partialReply=""
          onLoadOlder={loadOlder}
        />
      )}
      {error && <ErrorNotice message={error} onRetry={page ? undefined : retry} />}
      {page && <Composer draft={draft} locked={busy} failed={sendFailed} onSend={send} />}
    </section>
  )
}
