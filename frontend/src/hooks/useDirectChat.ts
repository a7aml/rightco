import { useCallback, useEffect, useState } from 'react'
import type { Message } from '../api/conversations'
import { getDirectMessages, sendDirectMessage } from '../api/directMessages'
import type { MessagePage } from '../api/directMessages'
import { messageOf } from '../errors'

const POLL_MS = 4000

function addMessages(known: Message[], added: Message[]): Message[] {
  const byId = new Map([...known, ...added].map((message) => [message.id, message]))
  return [...byId.values()].sort((a, b) => a.id - b.id)
}

/** Add the latest page. After a long pause there can be a gap, and then only the page is kept. */
function addLatest(known: MessagePage | null, latest: MessagePage): MessagePage {
  const lastKnownId = known?.messages.at(-1)?.id ?? 0
  const hasGap = latest.has_more && latest.messages[0].id > lastKnownId
  if (!known || hasGap) return latest
  return { ...known, messages: addMessages(known.messages, latest.messages) }
}

/** The chat between two people who both said yes. It looks for new messages while the page is visible. */
export function useDirectChat(connectionId: string) {
  const [page, setPage] = useState<MessagePage | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sendFailed, setSendFailed] = useState(false)

  const load = useCallback(async () => {
    const latest = await getDirectMessages(connectionId)
    setPage((known) => addLatest(known, latest))
  }, [connectionId])

  const loadFirst = useCallback(
    () => load().catch((failure: unknown) => setError(messageOf(failure))),
    [load],
  )

  useEffect(() => {
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    void loadFirst()
  }, [loadFirst])

  const isOpen = page !== null
  useEffect(() => {
    if (!isOpen) return
    let isLoading = false
    const timer = setInterval(() => {
      if (document.hidden || isLoading) return
      isLoading = true
      // A failed check is silent, because the next one follows in a moment.
      load()
        .catch(() => {})
        .finally(() => (isLoading = false))
    }, POLL_MS)
    return () => clearInterval(timer)
  }, [isOpen, load])

  /** Returns false when it failed, so the user can try again. */
  async function run(action: () => Promise<void>): Promise<boolean> {
    setBusy(true)
    setError(null)
    try {
      await action()
      return true
    } catch (failure) {
      setError(messageOf(failure))
      return false
    } finally {
      setBusy(false)
    }
  }

  async function send(content: string) {
    const sent = await run(async () => {
      const message = await sendDirectMessage(connectionId, content)
      setPage((known) => known && { ...known, messages: addMessages(known.messages, [message]) })
    })
    setSendFailed(!sent)
    return sent
  }

  const loadOlder = () =>
    run(async () => {
      if (!page) return
      const older = await getDirectMessages(connectionId, page.messages[0].id)
      setPage(
        (known) =>
          known && {
            messages: addMessages(known.messages, older.messages),
            has_more: older.has_more,
          },
      )
    })

  function retry() {
    setError(null)
    void loadFirst()
  }

  return { page, busy, error, sendFailed, send, loadOlder, retry }
}
