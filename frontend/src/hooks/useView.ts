import { useCallback, useEffect, useState } from 'react'
import { flushSync } from 'react-dom'

/** The pages of a logged-in user. */
const PAGES = ['chat', 'chats', 'profile', 'find', 'connections', 'help', 'reports'] as const
const VIEWS = ['home', 'signup', 'login', 'privacy', ...PAGES] as const

export type Page = (typeof PAGES)[number]
export type View = (typeof VIEWS)[number]

export const findPage = (view: View) => PAGES.find((page) => page === view)

interface Place {
  view: View
  /** The chat or person that is open on the page, from a link such as #chats/123. */
  openId: string | null
}

function readPlace(): Place {
  const [name, id] = location.hash.slice(1).split('/')
  const view = VIEWS.find((known) => known === name) ?? 'home'
  // It becomes part of a request, so nothing but an id may pass.
  return { view, openId: id && /^[\w-]+$/.test(id) ? id : null }
}

/** Keeps the current view in the URL, so refresh and the Back button work. */
export function useView() {
  const [place, setPlace] = useState(readPlace)

  useEffect(() => {
    const sync = () => setPlace(readPlace())
    addEventListener('popstate', sync)
    return () => removeEventListener('popstate', sync)
  }, [])

  const openView = useCallback((next: View) => {
    const current = readPlace().view
    if (next === current) return
    history.pushState(null, '', next === 'home' ? location.pathname : `#${next}`)
    // The browser needs the new page drawn before the callback ends to animate towards it.
    const update = () => flushSync(() => setPlace({ view: next, openId: null }))
    // Between the pages of a logged-in user only the page moves, and CSS does that.
    const staysInside = findPage(current) && findPage(next)
    if (staysInside || !('startViewTransition' in document)) return update()
    // Rejects when the tab is hidden. The view has still changed, only without the motion.
    document.startViewTransition(update).ready.catch(() => {})
  }, [])

  /** For a logged-in user on a public page. Back must not return them there. */
  const openChatInstead = useCallback(() => {
    history.replaceState(null, '', '#chat')
    setPlace({ view: 'chat', openId: null })
  }, [])

  return { ...place, openView, openChatInstead }
}
