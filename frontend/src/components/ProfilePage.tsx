import { useEffect, useRef } from 'react'
import { TOPIC_LABELS, describeMissing, findTopic, labelOf } from '../api/profile'
import type { Profile, TopicName } from '../api/profile'
import type { ConversationState } from '../hooks/useConversation'
import type { Drafts } from '../hooks/useDrafts'
import type { ProfileState } from '../hooks/useProfile'
import { ConfirmProfile } from './ConfirmProfile'
import { LoadedProfile } from './LoadedProfile'
import { LogOutButton } from './LogOutButton'
import { Missing } from './Missing'
import { ProfileField } from './ProfileField'

const OTHER_TOPICS = TOPIC_LABELS.map(([name]) => name).filter((name) => name !== 'real_need')

interface Props {
  chat: ConversationState
  state: ProfileState
  drafts: Drafts
  /** Play the "real need" moment, which only follows the end of a conversation. */
  reveal: boolean
}

export function ProfilePage({ chat, state, drafts, reveal }: Props) {
  const main = useRef<HTMLElement>(null)

  useEffect(() => main.current?.focus({ preventScroll: true }), [])

  const field = (profile: Profile, name: TopicName) => ({
    text: findTopic(profile, name)?.summary ?? '',
    draft: drafts.read(name),
    onEdit: (text: string) => drafts.start(name, text),
    onType: (text: string) => drafts.write(name, () => text),
    onClose: () => drafts.remove(name),
    onSave: (summary: string) => state.save(name, summary),
  })

  return (
    <main ref={main} tabIndex={-1} className={`page-body profile ${reveal ? 'reveal' : ''}`}>
      <h1>Your profile</h1>
      <LoadedProfile chat={chat} state={state}>
        {(profile) => {
          const isFinished = profile.status === 'completed'
          const topics: TopicName[] = ['real_need', 'stated_need', ...OTHER_TOPICS]
          return (
            <>
              {isFinished ? (
                <ProfileField
                  label="What you really need"
                  className="real"
                  isUnderstood
                  {...field(profile, 'real_need')}
                />
              ) : (
                <section className="field real">
                  <div className="field-title">
                    <h2>What you really need</h2>
                  </div>
                  <p className="muted">Your agent tells you this when the chat is finished.</p>
                </section>
              )}
              <ProfileField
                label={labelOf('stated_need')}
                className="stated"
                {...field(profile, 'stated_need')}
              />
              {OTHER_TOPICS.map((name) => (
                <ProfileField key={name} label={labelOf(name)} {...field(profile, name)} />
              ))}
              {isFinished ? (
                <ConfirmProfile
                  confirmed={profile.confirmed}
                  editing={topics.some((name) => drafts.read(name) !== undefined)}
                  onConfirm={state.confirm}
                />
              ) : (
                <Missing href="#chat" action="Continue the chat">
                  {describeMissing(profile)}
                </Missing>
              )}
            </>
          )
        }}
      </LoadedProfile>
      <div className="profile-foot">
        <LogOutButton everywhere />
      </div>
    </main>
  )
}
