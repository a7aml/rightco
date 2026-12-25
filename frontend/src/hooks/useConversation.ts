import { useCallback, useEffect, useState } from 'react'
import * as api from '../api/conversations'
import type { Conversation, Reply } from '../api/conversations'
import { messageOf } from '../errors'

const STORAGE_KEY = 'rightco-conversation-id'
const POLL_MS = 2000
const MAX_POLLS = 60

const isWaiting = (conversation: Conversation) => conversation.messages.at(-1)?.role === 'user'

const withReply = (conversation: Conversation, { status, message }: Reply): Conversation => ({
  ...conversation,
  status,
  messages: [...conversation.messages.filter((m) => m.id !== message.id), message],
})

/** Another request, such as one from before a refresh, is already generating the answer. */
async function pollForReply(id: string): Promise<Conversation> {
  for (let i = 0; i < MAX_POLLS; i++) {
    await new Promise((resolve) => setTimeout(resolve, POLL_MS))
    const conversation = await api.getConversation(id)
    if (!isWaiting(conversation)) return conversation
  }
  throw new api.ApiError(0, 'The agent is taking too long. Please try again.')
}

async function answer(
  conversation: Conversation,
  onText: (text: string) => void,
): Promise<Conversation> {
  try {
    return withReply(conversation, await api.requestReply(conversation.id, onText))
  } catch (error) {
    if (error instanceof api.ApiError && error.status === 409) return pollForReply(conversation.id)
    throw error
  }
}

/** Restores the saved conversation, and answers a waiting message once the chat is open. */
export function useConversation(chatOpen: boolean) {
  const [savedId, setSavedId] = useState(() => localStorage.getItem(STORAGE_KEY))
  const [conversation, setConversation] = useState<Conversation | null>(null)
  const [busy, setBusy] = useState(savedId !== null)
  const [error, setError] = useState<string | null>(null)
  const [partialReply, setPartialReply] = useState('')

  const settle = useCallback(async (action: () => Promise<void>) => {
    try {
      await action()
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setBusy(false)
      setPartialReply('')
    }
  }, [])

  const showText = useCallback((text: string) => setPartialReply((shown) => shown + text), [])

  const run = useCallback(
    (action: () => Promise<void>) => {
      setBusy(true)
      setError(null)
      return settle(action)
    },
    [settle],
  )

  const leave = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY)
    setSavedId(null)
    setConversation(null)
    setError(null)
  }, [])

  const restore = useCallback(
    async (id: string) => {
      try {
        setConversation(await api.getConversation(id))
      } catch (failure) {
        if (failure instanceof api.ApiError && failure.status === 404) return leave()
        throw failure
      }
    },
    [leave],
  )

  useEffect(() => {
    const id = localStorage.getItem(STORAGE_KEY)
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    if (id) void settle(() => restore(id))
  }, [restore, settle])

  const needsAnswer = chatOpen && !busy && !error && conversation !== null && isWaiting(conversation)

  useEffect(() => {
    // This calls OpenAI, so it must not run while the user is only on the main page.
    // oxlint-disable-next-line react/set-state-in-effect
    if (needsAnswer) void run(async () => setConversation(await answer(conversation, showText)))
  }, [needsAnswer, conversation, run, showText])

  const start = () =>
    run(async () => {
      const created = await api.startConversation()
      localStorage.setItem(STORAGE_KEY, created.id)
      setSavedId(created.id)
      setConversation(created)
    })

  /** Returns false when the message was not saved, so the composer can restore the draft. */
  const send = async (content: string): Promise<boolean> => {
    if (!conversation) return false
    let saved = true
    await run(async () => {
      const pending = {
        ...conversation,
        messages: [...conversation.messages, { id: -Date.now(), role: 'user' as const, content }],
      }
      setConversation(pending)
      try {
        const reply = await api.sendMessage(conversation.id, content, showText)
        setConversation(withReply(pending, reply))
      } catch (failure) {
        const latest = await api.getConversation(conversation.id).catch(() => conversation)
        setConversation(latest)
        saved = latest.messages.slice(-2).some((m) => m.role === 'user' && m.content === content)
        throw failure
      }
    })
    return saved
  }

  const stop = () =>
    run(async () => {
      if (!conversation) return
      await api.stopConversation(conversation.id)
      setConversation({ ...conversation, status: 'stopped' })
    })

  const loadOlder = () =>
    run(async () => {
      if (!conversation) return
      const older = await api.getConversation(conversation.id, conversation.messages[0].id)
      setConversation({
        ...conversation,
        messages: [...older.messages, ...conversation.messages],
        has_more: older.has_more,
      })
    })

  return {
    savedId,
    conversation,
    busy,
    error,
    partialReply,
    waiting: conversation !== null && isWaiting(conversation),
    start,
    send,
    stop,
    loadOlder,
    leave,
    retry: () => (savedId ? run(() => restore(savedId)) : start()),
  }
}

export type ConversationState = ReturnType<typeof useConversation>
