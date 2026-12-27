import { firstName } from '../api/cofounders'
import { useConversation } from '../hooks/useConversation'
import { ChatThread } from './ChatThread'
import type { Draft } from './Composer'

interface Props {
  interviewId: string
  /** The co-founder this interview is for. */
  name: string
  draft: Draft
  onClose: () => void
}

export function InterviewPage({ interviewId, name, draft, onClose }: Props) {
  const chat = useConversation(true, interviewId)
  const isFinished = chat.conversation?.status === 'completed'

  return (
    <div className="chat">
      <div className="toolbar">
        <h1>Interview about building with {firstName(name)}</h1>
        {!isFinished && (
          <div className="toolbar-end">
            <button className="tool" onClick={onClose}>
              Continue later
            </button>
          </div>
        )}
      </div>
      <div className="chat-body">
        <ChatThread chat={chat} draft={draft} ended={isFinished}>
          {isFinished && (
            <div className="finish">
              <button className="primary" onClick={onClose}>
                See the summary
              </button>
            </div>
          )}
        </ChatThread>
      </div>
    </div>
  )
}
