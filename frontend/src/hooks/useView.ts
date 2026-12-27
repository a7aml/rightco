import { useCallback, useEffect, useState } from 'react'
import { flushSync } from 'react-dom'

/** The pages of a logged-in user. */
const PAGES = ['chat', 'profile', 'find', 'connections'] as const
const VIEWS = ['home', 'signup', 'login', ...PAGES] as const

export type Page = (typeof PAGES)[number]
export type View = (typeof VIEWS)[number]

export const findPage = (view: View) => PAGES.find((page) => page === view)

function readView(): View {
  return VIEWS.find((view) => view === location.hash.slice(1)) ?? 'home'
}

/** Keeps the current view in the URL, so refresh and the Back button work. */
export function useView() {
  const [view, setView] = useState(readView)

  useEffect(() => {
    const sync = () => setView(readView())
    addEventListener('popstate', sync)
    return () => removeEventListener('popstate', sync)
  }, [])

  const openView = useCallback((next: View) => {
    const current = readView()
    if (next === current) return
    history.pushState(null, '', next === 'home' ? location.pathname : `#${next}`)
    // The browser needs the new page drawn before the callback ends to animate towards it.
    const update = () => flushSync(() => setView(next))
    // Between the pages of a logged-in user only the page moves, and CSS does that.
    const staysInside = findPage(current) && findPage(next)
    if (staysInside || !('startViewTransition' in document)) return update()
    // Rejects when the tab is hidden. The view has still changed, only without the motion.
    document.startViewTransition(update).ready.catch(() => {})
  }, [])

  /** For a logged-in user on a public page. Back must not return them there. */
  const openChatInstead = useCallback(() => {
    history.replaceState(null, '', '#chat')
    setView('chat')
  }, [])

  return { view, openView, openChatInstead }
}
