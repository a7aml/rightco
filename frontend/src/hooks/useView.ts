import { useCallback, useEffect, useState } from 'react'
import { flushSync } from 'react-dom'

const VIEWS = ['home', 'signup', 'login', 'chat', 'profile', 'cofounders'] as const

export type View = (typeof VIEWS)[number]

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
    history.pushState(null, '', next === 'home' ? location.pathname : `#${next}`)
    // The browser needs the new page drawn before the callback ends to animate towards it.
    const update = () => flushSync(() => setView(next))
    if (!('startViewTransition' in document)) return update()
    // Rejects when the tab is hidden. The view has still changed, only without the motion.
    document.startViewTransition(update).ready.catch(() => {})
  }, [])

  return { view, openView }
}
