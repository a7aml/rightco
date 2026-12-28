import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { firstName } from '../api/cofounders'
import type { Person } from '../api/cofounders'
import { CATEGORIES, sendReport } from '../api/reports'
import type { Category } from '../api/reports'
import { messageOf } from '../errors'
import { MAX_LENGTH } from './Composer'
import type { Draft } from './Composer'
import { ErrorNotice } from './ErrorNotice'

interface Props {
  /** Who the report is about, if it is about one person. */
  person?: Person
  /** There is a chat with this person that can be included. */
  hasChat: boolean
  draft: Draft
  onSent: () => void
}

/** The only way a report is ever sent: a person writes it and clicks Send. */
export function ReportForm({ person, hasChat, draft, onSent }: Props) {
  const [category, setCategory] = useState<Category | ''>(person ? 'person' : '')
  const [includeMessages, setIncludeMessages] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const name = person && firstName(person.name)

  async function submit(event: SubmitEvent) {
    event.preventDefault()
    if (saving || !category) return
    setSaving(true)
    setError(null)
    try {
      await sendReport({
        category,
        details: draft.text.trim(),
        person_id: person?.id ?? null,
        include_messages: includeMessages,
      })
      draft.setText(() => '')
      onSent()
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card report-form" onSubmit={submit}>
      <h2>{name ? `Tell us about ${name}` : 'Tell us what happened'}</h2>
      <p>
        A person reads every report. {name && `${name} is not told about it. `}This is not an emergency
        service. If anyone is in danger, call your local emergency number.
      </p>
      <div className="form-field">
        <label htmlFor="category">What is it about?</label>
        <select
          id="category"
          value={category}
          onChange={({ target }) => setCategory(target.value as Category)}
          required
        >
          <option value="" disabled>
            Choose one
          </option>
          {Object.entries(CATEGORIES).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      <div className="form-field">
        <label htmlFor="details">What happened?</label>
        <textarea
          id="details"
          rows={4}
          maxLength={MAX_LENGTH}
          value={draft.text}
          onChange={({ target }) => draft.setText(() => target.value)}
          required
        />
      </div>
      {hasChat && (
        <label className="check">
          <input
            type="checkbox"
            checked={includeMessages}
            onChange={({ target }) => setIncludeMessages(target.checked)}
          />
          Include our recent messages, up to 20
        </label>
      )}
      {error && <ErrorNotice message={error} />}
      <button className="primary" type="submit" disabled={saving || !category || !draft.text.trim()}>
        Send
      </button>
    </form>
  )
}
