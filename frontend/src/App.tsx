import { useEffect } from 'react'
import { AuthPage } from './components/AuthPage'
import { DemoStart } from './components/DemoStart'
import { ErrorNotice } from './components/ErrorNotice'
import { HomePage } from './components/HomePage'
import { PrivacyPage } from './components/PrivacyPage'
import { ThinkingLine } from './components/ThinkingLine'
import { Workspace } from './components/Workspace'
import { hasStartedDemo, isDemoPath } from './demo'
import { useAuth } from './hooks/useAuth'
import { useDrafts } from './hooks/useDrafts'
import { findPage, useView } from './hooks/useView'

export default function App() {
  const { view, openId, openView, openChatInstead } = useView()
  const { user: account, testMode, loading, error, retry } = useAuth()
  const isDemo = isDemoPath()
  // A demo only exists on its own page. Everywhere else its visitor is simply not logged in.
  const isInside = account && account.is_demo === isDemo && (!isDemo || hasStartedDemo())
  const user = isInside ? account : null
  // Kept here, so typed text survives when a login ends and the user logs in again.
  const drafts = useDrafts(user?.id)

  const page = findPage(view)
  // The privacy page is for everyone, also after logging in.
  const isPublicView = !page && view !== 'privacy'

  useEffect(() => {
    if (user && isPublicView) openChatInstead()
  }, [user, isPublicView, openChatInstead])

  if (view === 'privacy') return <PrivacyPage />
  if (isDemo && !user) {
    return <DemoStart loading={loading} isLoggedIn={account?.is_demo === false} />
  }
  if (user) {
    return (
      <>
        <Workspace
          key={user.id}
          page={page ?? 'chat'}
          openId={openId}
          openView={openView}
          userName={user.name}
          isAdmin={user.is_admin}
          drafts={drafts}
        />
        {testMode && <p className="test-mode">Test mode</p>}
      </>
    )
  }
  const notice = error && <ErrorNotice message={error} onRetry={retry} />
  if (view === 'home') {
    return (
      <HomePage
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
