import { useCallback, useEffect, useState } from 'react'
import { getDirectChats } from '../api/directMessages'
import type { DirectChatSummary } from '../api/directMessages'
import { messageOf } from '../errors'
import type { Page } from './useView'

const POLL_MS = 15_000

interface Loaded {
  chats: DirectChatSummary[]
  /** The page that was open when this was asked for. */
  page: Page
}

/** The user's chats with co-founders. It is checked on every page, for the unread count. */
export function useDirectChats(page: Page) {
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const [error, setError] = useState<string | null>(null)

  const reload = useCallback(async () => {
    try {
      const chats = await getDirectChats()
      setLoaded({ chats, page })
      setError(null)
    } catch (failure) {
      setError(messageOf(failure))
    }
  }, [page])

  useEffect(() => {
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    void reload()
    const timer = setInterval(() => {
      if (!document.hidden) void reload()
    }, POLL_MS)
    return () => clearInterval(timer)
  }, [reload])

  const chats = loaded?.chats ?? null
  return {
    chats,
    /** False while the list may miss a chat that was opened on another page. */
    isCurrent: loaded?.page === page,
    unread: chats?.reduce((sum, chat) => sum + chat.unread, 0) ?? 0,
    error,
    reload,
  }
}

export type DirectChatsState = ReturnType<typeof useDirectChats>
