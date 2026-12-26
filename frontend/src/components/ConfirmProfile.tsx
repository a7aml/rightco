import { useState } from 'react'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'

interface Props {
  confirmed: boolean
  editing: boolean
  onConfirm: () => Promise<void>
}

export function ConfirmProfile({ confirmed, editing, onConfirm }: Props) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function confirm() {
    setSaving(true)
    setError(null)
    try {
      await onConfirm()
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="finish">
      <div role="status">
        {confirmed && <p>Your profile is confirmed. You can now find a co-founder.</p>}
        {!confirmed && editing && <p>Save or cancel your edit before you confirm.</p>}
      </div>
      {error && <ErrorNotice message={error} />}
      {confirmed && (
        <a className="primary" href="#find">
          Find a co-founder
        </a>
      )}
      {!confirmed && (
        <button className="primary" onClick={confirm} disabled={saving || editing}>
          {error ? 'Try again' : 'Confirm my profile'}
        </button>
      )}
    </div>
  )
}
