import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError } from '../api/client'
import * as api from '../api/conversations'
import type { Conversation, Reply } from '../api/conversations'
import { undoChange } from '../api/profile'
import { messageOf } from '../errors'

const POLL_MS = 2000
const MAX_POLLS = 60

const isWaiting = (conversation: Conversation) => conversation.messages.at(-1)?.role === 'user'

const withReply = (conversation: Conversation, { status, message }: Reply): Conversation => ({
  ...conversation,
  status,
  messages: [...conversation.messages.filter((m) => m.id !== message.id), message],
})

const withUndone = (conversation: Conversation, changeId: number): Conversation => ({
  ...conversation,
  messages: conversation.messages.map((message) => ({
    ...message,
    changes: message.changes?.map((c) => (c.id === changeId ? { ...c, undone: true } : c)),
  })),
})

/** Another request, such as one from before a refresh, is already generating the answer. */
async function pollForReply(id: string): Promise<Conversation> {
  for (let i = 0; i < MAX_POLLS; i++) {
    await new Promise((resolve) => setTimeout(resolve, POLL_MS))
    const conversation = await api.getConversation(id)
    if (!isWaiting(conversation)) return conversation
  }
  throw new ApiError(0, 'Right.co AI is taking too long. Please try again.')
}

async function answer(
  conversation: Conversation,
  onText: (text: string) => void,
): Promise<Conversation> {
  try {
    return withReply(conversation, await api.requestReply(conversation.id, onText))
  } catch (error) {
    if (error instanceof ApiError && error.status === 409) return pollForReply(conversation.id)
    throw error
  }
}

/**
 * The given interview, or else the user's latest profile conversation. It starts or gets its
 * waiting answer once the chat is open.
 */
export function useConversation(chatOpen: boolean, interviewId?: string) {
  const [conversation, setConversation] = useState<Conversation | null>(null)
  const [loaded, setLoaded] = useState(false)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [partialReply, setPartialReply] = useState('')
  const hasLoaded = useRef(false)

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

  const load = useCallback(async () => {
    setConversation(
      await (interviewId ? api.getConversation(interviewId) : api.getCurrentConversation()),
    )
    setLoaded(true)
  }, [interviewId])

  const start = useCallback(
    async (startOver: boolean) => setConversation(await api.startConversation(startOver)),
    [],
  )

  useEffect(() => {
    // React repeats effects in development, and a second load could start a second conversation.
    if (hasLoaded.current) return
    hasLoaded.current = true
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    void settle(load)
  }, [load, settle])

  const isReady = chatOpen && !busy && !error
  const needsStart = isReady && loaded && conversation === null
  const needsAnswer = isReady && conversation !== null && isWaiting(conversation)

  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect
    if (needsStart) void run(() => start(false))
  }, [needsStart, run, start])

  useEffect(() => {
    // This calls OpenAI, so it must not run while the user is only on the main page.
    // oxlint-disable-next-line react/set-state-in-effect
    if (needsAnswer) void run(async () => setConversation(await answer(conversation, showText)))
  }, [needsAnswer, conversation, run, showText])

  async function undo(changeId: number) {
    if (!conversation) return
    await undoChange(conversation.id, changeId)
    setConversation((now) => now && withUndone(now, changeId))
  }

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
        // A change may have been undone while the agent was answering.
        setConversation((now) => withReply(now ?? pending, reply))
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
    conversation,
    busy,
    error,
    partialReply,
    waiting: conversation !== null && isWaiting(conversation),
    startNew: (startOver: boolean) => run(() => start(startOver)),
    send,
    undo,
    stop,
    loadOlder,
    retry: () => run(load),
  }
}

export type ConversationState = ReturnType<typeof useConversation>
