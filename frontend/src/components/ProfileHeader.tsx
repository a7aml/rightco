import { Clock } from 'lucide-react'
import { countFilled, findTopic } from '../api/profile'
import type { Profile } from '../api/profile'
import { Avatar } from './Avatar'

interface Props {
  profile: Profile
  userName: string
}

export function ProfileHeader({ profile, userName }: Props) {
  const story = findTopic(profile, 'story')?.summary
  const hours = findTopic(profile, 'time_commitment')?.summary
  const filled = countFilled(profile)
  const total = profile.topics.length

  return (
    <header className="card profile-head">
      <Avatar name={userName} large />
      <div className="profile-who">
        <h2>{userName}</h2>
        {story && <p className="clamp">{story}</p>}
        {hours && (
          <p className="with-icon">
            <Clock />
            <span className="clamp">{hours}</span>
          </p>
        )}
      </div>
      <div className="profile-progress">
        <p>
          {filled} of {total} parts filled in
        </p>
        <progress value={filled} max={total} aria-label="Profile completion" />
        <a className="primary" href="#chat">
          Update with Right.co AI
        </a>
      </div>
    </header>
  )
}
