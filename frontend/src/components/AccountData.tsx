import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { deleteAccount, exportAccount } from '../api/account'
import { messageOf } from '../errors'
import { ErrorNotice } from './ErrorNotice'
import { LogOutButton } from './LogOutButton'
import { PasswordField } from './PasswordField'

function saveFile(file: Blob) {
  const url = URL.createObjectURL(file)
  const link = document.createElement('a')
  link.href = url
  link.download = 'rightco-data.json'
  link.click()
  URL.revokeObjectURL(url)
}

/** What the user can do with the whole account. */
export function AccountData() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)

  async function run(action: () => Promise<void>) {
    setBusy(true)
    setError(null)
    try {
      await action()
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setBusy(false)
    }
  }

  function handleDelete(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const password = String(new FormData(event.currentTarget).get('password') ?? '')
    void run(async () => {
      await deleteAccount(password)
      location.hash = '#home'
    })
  }

  return (
    <section className="card account">
      <h2>Your data</h2>
      <p>
        Download everything Right.co stores about you, including the notes Right.co AI made.{' '}
        <a href="#privacy" target="_blank">
          How Right.co uses your data
        </a>
      </p>
      {error && <ErrorNotice message={error} />}
      {deleting ? (
        <form className="finish" onSubmit={handleDelete}>
          <h3>Delete your account?</h3>
          <p>
            This deletes your profile, chats, connections and reports immediately. The people you
            chat with lose those chats too. You cannot undo this.
          </p>
          <PasswordField isNew={false} />
          <div className="choices">
            <button className="primary" type="submit" disabled={busy}>
              Delete my account
            </button>
            <button
              className="link"
              type="button"
              onClick={() => {
                setDeleting(false)
                setError(null)
              }}
              disabled={busy}
            >
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <div className="choices">
          <button
            className="link"
            onClick={() => run(async () => saveFile(await exportAccount()))}
            disabled={busy}
          >
            Download my data
          </button>
          <LogOutButton everywhere />
          <button className="link" onClick={() => setDeleting(true)} disabled={busy}>
            Delete my account
          </button>
        </div>
      )}
    </section>
  )
}
