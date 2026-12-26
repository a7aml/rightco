import { useEffect, useRef, useState } from 'react'
import { TOPIC_LABELS, findTopic } from '../api/profile'
import type { Profile, TopicName } from '../api/profile'
import type { ProfileState } from '../hooks/useProfile'
import { AccountLinks } from './AccountLinks'
import { ConfirmProfile } from './ConfirmProfile'
import { ErrorNotice } from './ErrorNotice'
import { Headline } from './Headline'
import { ProfileField } from './ProfileField'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  state: ProfileState
  /** Play the "real need" moment, which only follows the end of a conversation. */
  reveal: boolean
  onStartOver: () => void
  onSearch: () => void
}

export function ProfilePage({ state, reveal, onStartOver, onSearch }: Props) {
  const { error, save, confirm, retry } = state
  // A copy from before the end still has the real need hidden.
  const profile = state.profile?.status === 'completed' ? state.profile : null
  const [openEdits, setOpenEdits] = useState(0)
  const main = useRef<HTMLElement>(null)

  useEffect(() => main.current?.focus({ preventScroll: true }), [])

  const field = (profile: Profile, name: TopicName) => ({
    text: findTopic(profile, name)?.summary ?? '',
    onSave: (summary: string) => save(name, summary),
    onEditingChange: (editing: boolean) => setOpenEdits((open) => open + (editing ? 1 : -1)),
  })
  const show = (text: string) => text || 'Nothing here yet.'

  return (
    <div className="profile">
      <header className="on-navy">
        <Headline />
        <AccountLinks />
      </header>
      <main ref={main} tabIndex={-1} aria-label="Your profile" className={reveal ? 'reveal' : ''}>
        {error && <ErrorNotice message={error} onRetry={retry} />}
        {!profile && !error && <ThinkingLine label="Loading your profile" />}
        {profile && (
          <>
            <ProfileField
              label="What you said you need"
              className="stated"
              {...field(profile, 'stated_need')}
            >
              {show(field(profile, 'stated_need').text)}
            </ProfileField>
            <ProfileField
              label="What you really need"
              className="real"
              {...field(profile, 'real_need')}
            >
              <mark>{show(field(profile, 'real_need').text)}</mark>
            </ProfileField>
            {TOPIC_LABELS.filter(([name]) => name !== 'real_need').map(([name, label]) => (
              <ProfileField key={name} label={label} {...field(profile, name)}>
                {show(field(profile, name).text)}
              </ProfileField>
            ))}
            <ConfirmProfile
              confirmed={profile.confirmed}
              editing={openEdits > 0}
              onConfirm={confirm}
              onSearch={onSearch}
            />
          </>
        )}
        <button className="link" onClick={onStartOver}>
          Start a new conversation
        </button>
      </main>
    </div>
  )
}
