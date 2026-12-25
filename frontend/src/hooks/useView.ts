import { useCallback, useEffect, useState } from 'react'
import { flushSync } from 'react-dom'

export type View = 'home' | 'chat'

const CHAT_HASH = '#chat'

const readView = (): View => (location.hash === CHAT_HASH ? 'chat' : 'home')

/** Keeps the current view in the URL, so refresh and the Back button work. */
export function useView() {
  const [view, setView] = useState(readView)

  useEffect(() => {
    const sync = () => setView(readView())
    addEventListener('popstate', sync)
    return () => removeEventListener('popstate', sync)
  }, [])

  const openView = useCallback((next: View) => {
    history.pushState(null, '', next === 'chat' ? CHAT_HASH : location.pathname + location.search)
    // The browser needs the new page drawn before the callback ends to animate towards it.
    const update = () => flushSync(() => setView(next))
    if ('startViewTransition' in document) document.startViewTransition(update)
    else update()
  }, [])

  return { view, openView }
}
