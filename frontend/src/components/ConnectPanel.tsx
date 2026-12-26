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
          Connect
        </button>
      </div>
    )
  }
  return (
    <section className="finish">
      <h3>Your agent will send this to {name}</h3>
      <blockquote>{introduction}</blockquote>
      <p>
        {name} will also see your name and your profile: story, skills, project, what you asked for,
        what you really need, goals, commitment and working style.
      </p>
      <p>
        If they agree, your agent interviews them and gives you a very short summary, and then you
        decide. Your money details stay hidden until you become co-founders. Your email is never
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
