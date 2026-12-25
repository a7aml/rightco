import { useEffect, useRef, useState } from 'react'
import type { ReactNode, SubmitEvent } from 'react'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'

const MAX_LENGTH = 1000

interface Props {
  label: string
  text: string
  className?: string
  onSave: (text: string) => Promise<void>
  onEditingChange: (editing: boolean) => void
  children: ReactNode
}

/** One part of the profile. `children` is how its text looks when it is not being edited. */
export function ProfileField(props: Props) {
  const { label, text, className = '', onSave, onEditingChange, children } = props
  const [draft, setDraft] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const editButton = useRef<HTMLButtonElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const wasEditing = useRef(false)
  const editing = draft !== null

  useEffect(() => {
    if (editing) {
      input.current?.focus()
      input.current?.setSelectionRange(MAX_LENGTH, MAX_LENGTH)
    } else if (wasEditing.current) editButton.current?.focus()
    wasEditing.current = editing
  }, [editing])

  function edit() {
    setDraft(text)
    onEditingChange(true)
  }

  function close() {
    setDraft(null)
    setError(null)
    onEditingChange(false)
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
      close()
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className={`field ${className}`}>
      <h2>{label}</h2>
      {editing ? (
        <form onSubmit={save}>
          <textarea
            ref={input}
            aria-label={label}
            rows={3}
            maxLength={MAX_LENGTH}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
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
          <p>{children}</p>
          <button ref={editButton} className="link" aria-label={`Edit ${label}`} onClick={edit}>
            Edit
          </button>
        </>
      )}
    </section>
  )
}
