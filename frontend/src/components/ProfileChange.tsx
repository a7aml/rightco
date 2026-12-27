import { useRef, useState } from 'react'
import type { ProfileChange as Change } from '../api/conversations'
import { labelOf } from '../api/profile'
import { messageOf } from '../errors'

interface Props {
  change: Change
  /** Changed just now, so it is worth animating. */
  isNew?: boolean
  /** Left out when the profile has moved on, or the chat can only be read. */
  onUndo?: () => Promise<void>
}

/** What a reply changed in the profile, shown below it. */
export function ProfileChange({ change, isNew, onUndo }: Props) {
  const line = useRef<HTMLParagraphElement>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const label = labelOf(change.topic)

  async function undo() {
    setSaving(true)
    setError(null)
    try {
      await onUndo!()
      // The button is gone now, so the keyboard would lose its place.
      line.current?.focus()
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="change">
      <p ref={line} className="change-label" tabIndex={-1} role="status">
        {label} {change.undone ? 'is back to what it was' : 'changed'}
      </p>
      <p className={isNew ? 'learned' : undefined}>
        {change.undone ? <s>{change.summary}</s> : <mark>{change.summary}</mark>}
      </p>
      {onUndo && !change.undone && (
        <button
          className="link"
          aria-label={`Undo the change to ${label}`}
          onClick={undo}
          disabled={saving}
        >
          Undo
        </button>
      )}
      {error && <p role="alert">{error}</p>}
    </div>
  )
}
