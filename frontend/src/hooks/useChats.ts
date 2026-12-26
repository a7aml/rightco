import { useCallback, useEffect, useState } from 'react'
import * as api from '../api/conversations'
import type { ChatSummary } from '../api/conversations'
import { messageOf } from '../errors'

/** The user's chats, newest first, one page at a time. */
export function useChats() {
  const [chats, setChats] = useState<ChatSummary[] | null>(null)
  const [hasMore, setHasMore] = useState(false)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async (shown: ChatSummary[]) => {
    try {
      const page = await api.getChats(shown.at(-1)?.id)
      setChats([...shown, ...page.chats])
      setHasMore(page.has_more)
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setBusy(false)
    }
  }, [])

  useEffect(() => {
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    void load([])
  }, [load])

  function loadMore() {
    setBusy(true)
    setError(null)
    void load(chats ?? [])
  }

  return { chats, hasMore, busy, error, loadMore }
}
