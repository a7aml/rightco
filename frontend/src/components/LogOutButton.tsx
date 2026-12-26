import { LogOut } from 'lucide-react'
import { useState } from 'react'
import { logOut, logOutEverywhere } from '../api/auth'
import { messageOf } from '../errors'

/** `everywhere` logs out of all devices. */
export function LogOutButton({ everywhere = false }: { everywhere?: boolean }) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function run() {
    setSaving(true)
    setError(null)
    try {
      await (everywhere ? logOutEverywhere() : logOut())
    } catch (failure) {
      setError(messageOf(failure))
      setSaving(false)
    }
  }

  return (
    <>
      {error && <p role="alert">{error}</p>}
      {everywhere ? (
        <button className="link" onClick={run} disabled={saving}>
          Log out of all devices
        </button>
      ) : (
        <button className="side-item" onClick={run} disabled={saving}>
          <LogOut />
          <span className="side-label">Log out</span>
        </button>
      )}
    </>
  )
}
