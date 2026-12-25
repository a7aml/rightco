import { useState } from 'react'
import { AuthPage } from './components/AuthPage'
import { ErrorNotice } from './components/ErrorNotice'
import { HomePage } from './components/HomePage'
import { ThinkingLine } from './components/ThinkingLine'
import { Workspace } from './components/Workspace'
import { useAuth } from './hooks/useAuth'
import { useView } from './hooks/useView'

export default function App() {
  const { view, openView } = useView()
  const { user, testMode, loading, error, retry } = useAuth()
  // Kept here, so an unsent message survives when a login ends and the user logs in again.
  const [drafts, setDrafts] = useState<Record<string, string>>({})

  if (user) {
    const setDraft = (update: (text: string) => string) =>
      setDrafts((all) => ({ ...all, [user.id]: update(all[user.id] ?? '') }))
    const draft = { text: drafts[user.id] ?? '', setText: setDraft }
    return (
      <>
        <Workspace key={user.id} view={view} openView={openView} draft={draft} />
        {testMode && <p className="test-mode">Test mode</p>}
      </>
    )
  }
  const notice = error && <ErrorNotice message={error} onRetry={retry} />
  if (view === 'home') {
    return (
      <HomePage
        buttonLabel="Start talking"
        loading={loading || error !== null}
        onOpen={() => openView('signup')}
        account={
          !loading && (
            <button className="link" onClick={() => openView('login')}>
              Log in
            </button>
          )
        }
        notice={notice}
      />
    )
  }
  if (loading || error) {
    return <main className="loading">{notice || <ThinkingLine label="Loading" />}</main>
  }
  const mode = view === 'signup' ? 'signup' : 'login'
  return (
    <AuthPage
      key={mode}
      mode={mode}
      onSwitch={() => openView(mode === 'signup' ? 'login' : 'signup')}
      onDone={() => openView('chat')}
    />
  )
}
