import { Composer } from './components/Composer'
import { EndNotice } from './components/EndNotice'
import { KnowledgePanel } from './components/KnowledgePanel'
import { MessageList } from './components/MessageList'
import { Welcome } from './components/Welcome'
import { useConversation } from './hooks/useConversation'

const showKnowledge = new URLSearchParams(location.search).has('dev')

export default function App() {
  const chat = useConversation()
  const { conversation, busy, waiting } = chat

  return (
    <div className="app">
      <main>
        <header>
          <span className="brand">Rightco</span>
          {conversation?.status === 'active' && (
            <button className="link" onClick={chat.stop} disabled={busy}>
              Stop here
            </button>
          )}
        </header>
        {!chat.savedId && <Welcome busy={busy} onStart={chat.start} />}
        {conversation && (
          <MessageList
            messages={conversation.messages}
            hasMore={conversation.has_more}
            busy={busy}
            thinking={busy && waiting}
            partialReply={chat.partialReply}
            onLoadOlder={chat.loadOlder}
          />
        )}
        {chat.error && (
          <div className="error" role="alert">
            <p>{chat.error}</p>
            {(waiting || !conversation) && (
              <button className="link" onClick={chat.retry}>
                Try again
              </button>
            )}
          </div>
        )}
        {conversation && conversation.status !== 'active' && !busy && (
          <EndNotice completed={conversation.status === 'completed'} onStartOver={chat.leave} />
        )}
        {conversation && conversation.status !== 'completed' && (
          <Composer locked={busy || waiting} onSend={chat.send} />
        )}
      </main>
      {showKnowledge && conversation && (
        <KnowledgePanel
          conversationId={conversation.id}
          messageCount={conversation.messages.length}
        />
      )}
    </div>
  )
}
