import { useState } from 'react'

interface Props {
  name: string
  introduction: string
  busy: boolean
  onConnect: () => void
}

/** Shows exactly what will be shared before anything is sent. */
export function ConnectPanel({ name, introduction, busy, onConnect }: Props) {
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
        {name} will also see your profile: story, skills, project, what you asked for, what you
        really need, goals, commitment and working style.
      </p>
      <p>
        If {name} agrees, Right.co AI asks {name} about what is still unknown and gives you both a
        very short summary, without amounts of money. A private chat opens only if you both say yes. Your name, email and money
        details are never shown.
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
