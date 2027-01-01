import type { ReactNode } from 'react'
import type { Profile } from '../api/profile'
import type { ConversationState } from '../hooks/useConversation'
import type { ProfileState } from '../hooks/useProfile'
import { ErrorNotice } from './ErrorNotice'
import { Missing } from './Missing'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  chat: ConversationState
  state: ProfileState
  children: (profile: Profile) => ReactNode
}

/** Waits for the profile. Without a chat there is none yet. */
export function LoadedProfile({ chat, state, children }: Props) {
  const { conversation } = chat
  const { profile } = state

  if (!conversation && !chat.busy && !chat.error) {
    return (
      <Missing href="#chat" action="Talk to Right.co AI">
        Right.co AI does not know you yet. Start with a short conversation about you.
      </Missing>
    )
  }
  // A copy from before the end still has the real need hidden.
  const isOld = conversation?.status === 'completed' && profile?.status !== 'completed'
  if (conversation && profile && !isOld) return children(profile)
  const error = conversation ? state.error : chat.error
  if (!error) return <ThinkingLine label="Loading your profile" />
  return <ErrorNotice message={error} onRetry={conversation ? state.retry : chat.retry} />
}
