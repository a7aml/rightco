import { useState } from 'react'
import { firstName } from '../api/cofounders'

interface Props {
  name: string
  introduction: string
  busy: boolean
  onConnect: () => void
}

/** Shows exactly what will be shared before anything is sent. */
export function ConnectPanel({ name: fullName, introduction, busy, onConnect }: Props) {
  const name = firstName(fullName)
  const [checking, setChecking] = useState(false)

  if (!checking) {
    return (
      <div className="finish">
        <button className="primary" onClick={() => setChecking(true)}>
          Connect with {name}
        </button>
      </div>
    )
  }
  return (
    <section className="card finish">
      <h3>{name} will receive this message</h3>
      <blockquote>{introduction}</blockquote>
      <p>
        {name} will also see your name and your profile: story, skills, project, what you asked for,
        what you really need, goals, commitment and working style.
      </p>
      <p>
        If {name} agrees, Rightco AI interviews {name} and gives you both a very short summary. Then
        you decide. Your money details stay hidden until you become co-founders. Your email is never
        shown.
      </p>
      <div className="choices">
        <button className="primary" onClick={onConnect} disabled={busy}>
          Send request
        </button>
        <button className="link" onClick={() => setChecking(false)} disabled={busy}>
          Cancel
        </button>
      </div>
    </section>
  )
}
