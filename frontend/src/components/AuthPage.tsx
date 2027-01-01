import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { logIn, signUp } from '../api/auth'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'
import { Headline } from './Headline'
import { PasswordField } from './PasswordField'

interface Props {
  mode: 'signup' | 'login'
  onSwitch: () => void
  onDone: () => void
}

export function AuthPage({ mode, onSwitch, onDone }: Props) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const isSignup = mode === 'signup'

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (saving) return
    const data = new FormData(event.currentTarget)
    const read = (name: string) => String(data.get(name) ?? '')
    const credentials = { email: read('email').trim(), password: read('password') }
    setSaving(true)
    setError(null)
    try {
      await (isSignup ? signUp({ name: read('name'), ...credentials, accepts_privacy: data.has('privacy') }) : logIn(credentials))
      onDone()
    } catch (failure) {
      setError(messageOf(failure))
      setSaving(false)
    }
  }

  return (
    <div className="auth">
      <header className="on-navy">
        <span className="brand">Right.co</span>
        <Headline as="p" />
        <div className="auth-example">
          <p>What a Sample founder really needs</p>
          <p>
            <mark>Someone who can sell the finished app.</mark>
          </p>
        </div>
      </header>
      <main>
        <h1>{isSignup ? 'Create your account' : 'Log in'}</h1>
        <form method="post" onSubmit={submit}>
          {isSignup && (
            <div className="form-field">
              <label htmlFor="name">Name</label>
              <input id="name" name="name" autoComplete="name" maxLength={100} required autoFocus />
            </div>
          )}
          <div className="form-field">
            <label htmlFor="email">Email</label>
            <input
              id="email"
              name="email"
              type="email"
              autoComplete="username"
              maxLength={254}
              required
              autoFocus={!isSignup}
            />
          </div>
          <PasswordField isNew={isSignup} />
          {isSignup && (
            <label className="check">
              <input name="privacy" type="checkbox" required />
              <span>
                I have read{' '}
                <a href="#privacy" target="_blank">
                  how Right.co uses my data
                </a>
                , including that OpenAI processes my answers
              </span>
            </label>
          )}
          {error && <ErrorNotice message={error} />}
          <button className="primary" type="submit" disabled={saving}>
            {isSignup ? 'Create account' : 'Log in'}
          </button>
        </form>
        <p>
          {isSignup ? 'Already have an account? ' : 'New to Right.co? '}
          <button className="link inline" onClick={onSwitch}>
            {isSignup ? 'Log in' : 'Create an account'}
          </button>
        </p>
      </main>
    </div>
  )
}
