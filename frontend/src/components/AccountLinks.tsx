import { useState } from 'react'
import { logOut, logOutEverywhere } from '../api/auth'
import { messageOf } from '../errors'

/** `everywhere` also offers to log out of all devices. */
export function AccountLinks({ everywhere = false }: { everywhere?: boolean }) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function run(action: () => Promise<void>) {
    setSaving(true)
    setError(null)
    try {
      await action()
    } catch (failure) {
      setError(messageOf(failure))
      setSaving(false)
    }
  }

  return (
    <div className="account">
      {error && <span role="alert">{error}</span>}
      {everywhere && (
        <button className="link" onClick={() => run(logOutEverywhere)} disabled={saving}>
          Log out of all devices
        </button>
      )}
      <button className="link" onClick={() => run(logOut)} disabled={saving}>
        Log out
      </button>
    </div>
  )
}
