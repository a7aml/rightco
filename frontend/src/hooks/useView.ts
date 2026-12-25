import { useCallback, useEffect, useState } from 'react'
import { flushSync } from 'react-dom'

type View = 'home' | 'chat' | 'profile'

function readView(): View {
  const name = location.hash.slice(1)
  return name === 'chat' || name === 'profile' ? name : 'home'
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
    if ('startViewTransition' in document) document.startViewTransition(update)
    else update()
  }, [])

  return { view, openView }
}
