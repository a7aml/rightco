import { Check } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { SubmitEvent } from 'react'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'

const MAX_LENGTH = 1000

interface Props {
  label: string
  text: string
  /** The text while it is being edited. Undefined when it is not. */
  draft: string | undefined
  className?: string
  /** Marks the text as something the agent understood. */
  isUnderstood?: boolean
  onEdit: (text: string) => void
  onType: (text: string) => void
  onClose: () => void
  onSave: (text: string) => Promise<void>
}

/** One part of the profile, which the user can edit in place. */
export function ProfileField(props: Props) {
  const { label, text, draft, className = '', isUnderstood, onEdit, onType, onClose, onSave } = props
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const editButton = useRef<HTMLButtonElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const editing = draft !== undefined
  // A draft that was left open on another page must not take the focus when the user returns.
  const wasEditing = useRef(editing)
  const action = text ? 'Edit' : 'Add'

  useEffect(() => {
    if (editing === wasEditing.current) return
    wasEditing.current = editing
    if (!editing) return editButton.current?.focus()
    input.current?.focus()
    input.current?.setSelectionRange(MAX_LENGTH, MAX_LENGTH)
  }, [editing])

  function edit() {
    setSaved(false)
    onEdit(text)
  }

  function close() {
    setError(null)
    onClose()
  }

  async function save(event: SubmitEvent) {
    event.preventDefault()
    const summary = draft?.trim()
    if (!summary || saving) return
    if (summary === text) return close()
    setSaving(true)
    setError(null)
    try {
      await onSave(summary)
      setSaved(true)
      close()
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className={`field ${className} ${editing ? '' : 'closed'}`}>
      <div className="field-title">
        <h2>{label}</h2>
        <span className="saved" role="status">
          {saved && (
            <>
              <Check />
              Saved
            </>
          )}
        </span>
      </div>
      {editing ? (
        <form onSubmit={save}>
          <textarea
            ref={input}
            aria-label={label}
            rows={3}
            maxLength={MAX_LENGTH}
            value={draft}
            // The text must not change while it is on its way.
            readOnly={saving}
            onChange={(event) => onType(event.target.value)}
          />
          {error && <ErrorNotice message={error} />}
          <button className="primary" type="submit" disabled={saving || !draft.trim()}>
            {error ? 'Try again' : 'Save'}
          </button>
          <button className="link" type="button" onClick={close} disabled={saving}>
            Cancel
          </button>
        </form>
      ) : (
        <>
          {text ? (
            <p className={saved ? 'learned' : undefined}>
              {isUnderstood ? <mark>{text}</mark> : text}
            </p>
          ) : (
            <p className="muted">Nothing here yet</p>
          )}
          <button
            ref={editButton}
            className="link"
            aria-label={`${action} ${label}`}
            onClick={edit}
          >
            {action}
          </button>
        </>
      )}
    </section>
  )
}
