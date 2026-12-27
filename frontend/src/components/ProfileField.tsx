import { Check, Pencil } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { ReactNode, SubmitEvent } from 'react'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'

const MAX_LENGTH = 1000

interface Props {
  label: string
  Icon?: LucideIcon
  /** A short remark below the title. */
  note?: string
  text: string
  /** The text while it is being edited. Undefined when it is not. */
  draft: string | undefined
  className?: string
  /** Marks the text with the highlighter. */
  isMarked?: boolean
  onEdit: (text: string) => void
  onType: (text: string) => void
  onClose: () => void
  onSave: (text: string) => Promise<void>
  /** Shown below the text, in the same card. */
  children?: ReactNode
}

/** One part of the profile, which the user can edit in place. */
export function ProfileField(props: Props) {
  const { label, Icon, note, text, draft, className = '', isMarked, children } = props
  const { onEdit, onType, onClose, onSave } = props
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const editButton = useRef<HTMLButtonElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const editing = draft !== undefined
  // A draft that was left open on another page must not take the focus when the user returns.
  const wasEditing = useRef(editing)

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
    <section className={`field ${className} ${saved ? 'just-saved' : ''}`}>
      <div className="field-title">
        {Icon && <Icon />}
        <h2>{label}</h2>
        <span className="saved" role="status">
          {saved && (
            <>
              <Check />
              Saved
            </>
          )}
        </span>
        {!editing && text && (
          <button
            ref={editButton}
            className="icon-button"
            aria-label={`Edit ${label}`}
            title={`Edit ${label}`}
            onClick={edit}
          >
            <Pencil />
          </button>
        )}
      </div>
      {note && <p className="muted small">{note}</p>}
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
          {text && <p>{isMarked ? <mark>{text}</mark> : text}</p>}
          {!text && (
            <p className="muted">
              Nothing here yet{' '}
              <button ref={editButton} className="link" aria-label={`Add ${label}`} onClick={edit}>
                Add
              </button>
            </p>
          )}
        </>
      )}
      {children}
    </section>
  )
}
