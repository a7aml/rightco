import type { ReactNode } from 'react'
import { describeMissing } from '../api/profile'
import type { ConversationState } from '../hooks/useConversation'
import type { ProfileState } from '../hooks/useProfile'
import { LoadedProfile } from './LoadedProfile'
import { Missing } from './Missing'

interface Props {
  chat: ConversationState
  state: ProfileState
  /** Shown once the profile is finished and confirmed. */
  children: ReactNode
}

/** Says what is still missing before the user can search, and where to fix it. */
export function ReadyProfile({ chat, state, children }: Props) {
  return (
    <LoadedProfile chat={chat} state={state}>
      {(profile) => {
        if (profile.status !== 'completed') {
          return (
            <Missing href="#chat" action="Continue with Right.co AI">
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
      }}
    </LoadedProfile>
  )
}
