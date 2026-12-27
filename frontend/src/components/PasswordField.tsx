import { useState } from 'react'

const MIN_LENGTH = 12
const MAX_LENGTH = 128

/** `isNew` tells password managers to suggest a password instead of filling one in. */
export function PasswordField({ isNew }: { isNew: boolean }) {
  const [visible, setVisible] = useState(false)

  return (
    <div className="form-field">
      <label htmlFor="password">Password</label>
      <div className="password">
        <input
          id="password"
          name="password"
          type={visible ? 'text' : 'password'}
          autoComplete={isNew ? 'new-password' : 'current-password'}
          minLength={isNew ? MIN_LENGTH : undefined}
          maxLength={MAX_LENGTH}
          aria-describedby={isNew ? 'password-hint' : undefined}
          autoCapitalize="none"
          spellCheck={false}
          required
        />
        <button
          className="link inline"
          type="button"
          aria-label={visible ? 'Hide password' : 'Show password'}
          onClick={() => setVisible(!visible)}
        >
          {visible ? 'Hide' : 'Show'}
        </button>
      </div>
      {isNew && (
        <p id="password-hint" className="muted">
          At least {MIN_LENGTH} characters
        </p>
      )}
    </div>
  )
}
