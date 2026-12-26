import { useState } from 'react'
import { useConversation } from '../hooks/useConversation'
import { ChatThread } from './ChatThread'

interface Props {
  interviewId: string
  /** The person whose agent asks the questions. */
  name: string
  onClose: () => void
}

export function InterviewPage({ interviewId, name, onClose }: Props) {
  const chat = useConversation(true, interviewId)
  const [text, setText] = useState('')
  const isFinished = chat.conversation?.status === 'completed'

  return (
    <div className="chat">
      <header className="on-navy">
        <h1 className="headline">Interview with {name}’s agent</h1>
        {!isFinished && (
          <button className="link" onClick={onClose}>
            Continue later
          </button>
        )}
      </header>
      <div className="chat-body">
        <ChatThread chat={chat} draft={{ text, setText }}>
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
