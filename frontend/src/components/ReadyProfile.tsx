import type { ReactNode } from 'react'
import { TOPIC_LABELS, findTopic } from '../api/profile'
import type { Profile } from '../api/profile'
import type { ConversationState } from '../hooks/useConversation'
import type { ProfileState } from '../hooks/useProfile'
import { ErrorNotice } from './ErrorNotice'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  chat: ConversationState
  state: ProfileState
  /** Shown once the profile is finished and confirmed. */
  children: ReactNode
}

/** Says what is still missing before the user can search, and where to fix it. */
export function ReadyProfile({ chat, state, children }: Props) {
  const { conversation } = chat
  const { profile } = state

  if (!conversation && !chat.busy && !chat.error) {
    return (
      <Missing href="#chat" action="Start the chat">
        Your agent does not know you yet. Tell it about yourself first.
      </Missing>
    )
  }
  if (!conversation || !profile) {
    const error = conversation ? state.error : chat.error
    if (!error) return <ThinkingLine label="Loading your profile" />
    return <ErrorNotice message={error} onRetry={conversation ? state.retry : chat.retry} />
  }
  if (profile.status !== 'completed') {
    return (
      <Missing href="#chat" action="Continue the chat">
        {describeMissing(profile)}
      </Missing>
    )
  }
  if (!profile.confirmed) {
    return (
      <Missing href="#profile" action="Check your profile">
        Your profile is complete, but you have not confirmed it yet.
      </Missing>
    )
  }
  return children
}

/** The real need is the agent's own conclusion, so it is not something the user can add. */
function describeMissing(profile: Profile) {
  const missing = TOPIC_LABELS.filter(
    ([name]) => name !== 'real_need' && findTopic(profile, name)?.understanding !== 'enough',
  ).map(([, label]) => label.toLowerCase())
  if (missing.length === 0) return 'Your chat is almost done. Answer the last question first.'
  return `Your agent still has to learn more about: ${new Intl.ListFormat('en').format(missing)}.`
}

function Missing({ href, action, children }: { href: string; action: string; children: ReactNode }) {
  return (
    <div className="missing">
      <p>{children}</p>
      <a className="primary" href={href}>
        {action}
      </a>
    </div>
  )
}
