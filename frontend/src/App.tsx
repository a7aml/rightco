import { Composer } from './components/Composer'
import { EndNotice } from './components/EndNotice'
import { Headline } from './components/Headline'
import { HomePage } from './components/HomePage'
import { KnowledgePanel } from './components/KnowledgePanel'
import { MessageList } from './components/MessageList'
import { useConversation } from './hooks/useConversation'
import { useView } from './hooks/useView'

const showKnowledge = new URLSearchParams(location.search).has('dev')

export default function App() {
  const { view, openView } = useView()
  const chat = useConversation(view === 'chat')
  const { conversation, savedId, busy, waiting } = chat

  function openChat() {
    if (!savedId && !busy) void chat.start()
    openView('chat')
  }

  function startOver() {
    chat.leave()
    openView('home')
  }

  const hasChat = savedId !== null || busy || chat.error !== null
  if (view === 'home' || !hasChat) {
    return <HomePage hasConversation={savedId !== null} onOpenChat={openChat} />
  }

  return (
    <div className="chat">
      <main>
        <header>
          <Headline />
          {conversation?.status === 'active' && (
            <button className="link" onClick={chat.stop} disabled={busy}>
              Stop here
            </button>
          )}
        </header>
        {busy && !conversation && <p role="status">Opening your conversation</p>}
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
          <EndNotice completed={conversation.status === 'completed'} onStartOver={startOver} />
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
