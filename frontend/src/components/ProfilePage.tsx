import { BookOpen, CalendarClock, Hammer, Handshake, Target, Wallet, Wrench } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { useIsDemo } from '../demo'
import { describeMissing, findTopic, labelOf } from '../api/profile'
import type { Profile, TopicName } from '../api/profile'
import type { ConversationState } from '../hooks/useConversation'
import type { Drafts } from '../hooks/useDrafts'
import type { ProfileState } from '../hooks/useProfile'
import { AccountData } from './AccountData'
import { ConfirmProfile } from './ConfirmProfile'
import { LoadedProfile } from './LoadedProfile'
import { Missing } from './Missing'
import { ProfileField } from './ProfileField'
import { ProfileHeader } from './ProfileHeader'

const TOPICS: { name: TopicName; Icon: LucideIcon; note?: string }[] = [
  { name: 'story', Icon: BookOpen },
  { name: 'skills_and_experience', Icon: Wrench },
  { name: 'project_and_stage', Icon: Hammer },
  { name: 'long_term_goals', Icon: Target },
  { name: 'time_commitment', Icon: CalendarClock },
  { name: 'working_style', Icon: Handshake },
  { name: 'money_and_equity', Icon: Wallet, note: 'Nobody else can read this' },
]

interface Props {
  chat: ConversationState
  state: ProfileState
  drafts: Drafts
  userName: string
  /** Play the "real need" moment, which only follows the end of a conversation. */
  reveal: boolean
}

export function ProfilePage({ chat, state, drafts, userName, reveal }: Props) {
  const isDemo = useIsDemo()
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
          const statedNeed = (
            <ProfileField
              label={labelOf('stated_need')}
              className="stated"
              {...field(profile, 'stated_need')}
            />
          )
          return (
            <>
              <ProfileHeader profile={profile} userName={userName} />
              {isFinished ? (
                <ProfileField
                  label="What you really need"
                  className="card real"
                  isMarked
                  {...field(profile, 'real_need')}
                >
                  {statedNeed}
                </ProfileField>
              ) : (
                <section className="card field real">
                  <div className="field-title">
                    <h2>What you really need</h2>
                  </div>
                  <p className="muted">You will see this when your talk with Right.co AI is finished.</p>
                  {statedNeed}
                </section>
              )}
              <div className="cards two">
                {TOPICS.map(({ name, ...look }) => (
                  <ProfileField
                    key={name}
                    label={labelOf(name)}
                    className="card"
                    {...look}
                    {...field(profile, name)}
                  />
                ))}
              </div>
              {isFinished ? (
                <ConfirmProfile
                  confirmed={profile.confirmed}
                  editing={profile.topics.some(({ topic }) => drafts.read(topic) !== undefined)}
                  onConfirm={state.confirm}
                />
              ) : (
                <Missing href="#chat" action="Continue with Right.co AI">
                  {describeMissing(profile)}
                </Missing>
              )}
            </>
          )
        }}
      </LoadedProfile>
      {/* A demo account has no password, and is deleted by itself. */}
      {!isDemo && <AccountData />}
    </main>
  )
}
