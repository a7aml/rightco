import { TOPIC_LABELS, countUnderstood, findTopic } from '../api/profile'
import type { ProfileState } from '../hooks/useProfile'
import { ErrorNotice } from './ErrorNotice'
import { ThinkingLine } from './ThinkingLine'
import { TopicSummary } from './TopicSummary'

const STATUS = { none: 'not started', partial: 'learning', enough: 'understood' }

export function UnderstandingPanel({ profile, fresh, settle, error, retry }: ProfileState) {
  const understood = profile ? countUnderstood(profile) : 0
  const isEmpty = profile?.topics.every((topic) => topic.understanding === 'none')

  return (
    <>
      <h2>What I understand about you</h2>
      {profile && (
        <div className="progress">
          <p>
            {profile.status === 'completed'
              ? 'Enough to start'
              : `${understood} of ${TOPIC_LABELS.length} understood`}
          </p>
          <progress value={understood} max={TOPIC_LABELS.length} aria-label="Topics understood" />
        </div>
      )}
      {error && <ErrorNotice message={error} onRetry={retry} />}
      {!profile && !error && <ThinkingLine label="Loading what I understand" />}
      {isEmpty && <p className="muted">This fills in as you talk.</p>}
      {profile && (
        <ul className="topics">
          {TOPIC_LABELS.map(([name, label]) => {
            const topic = findTopic(profile, name)
            const understanding = topic?.understanding ?? 'none'
            // The conclusion itself is kept for the profile page.
            const isHeldBack = name === 'real_need'
            return (
              <li key={name}>
                <h3>{label}</h3>
                <span className="status">{STATUS[understanding]}</span>
                {isHeldBack && understanding !== 'none' && (
                  <p className="muted">
                    {profile.status === 'completed'
                      ? 'See it in your profile.'
                      : 'You will see this when we finish.'}
                  </p>
                )}
                {!isHeldBack && topic?.summary && (
                  <TopicSummary
                    key={topic.summary + understanding}
                    text={topic.summary}
                    fresh={fresh.includes(name)}
                    onPlayed={() => settle(name)}
                  />
                )}
              </li>
            )
          })}
        </ul>
      )}
    </>
  )
}
