import { ApiError, open, request, unreachable } from './client'
import type { TopicName } from './profile'

export type Status = 'active' | 'stopped' | 'completed'

/** Something in the profile that a reply changed. */
export interface ProfileChange {
  id: number
  topic: TopicName
  summary: string
  undone: boolean
}

/** Why a person may be needed. The AI only raises the flag, and the app decides what to show. */
export type Handover = 'distress' | 'danger' | 'professional_advice'

export interface Message {
  id: number
  role: 'user' | 'agent'
  content: string
  changes?: ProfileChange[]
  handover?: Handover | 'none'
  /** Only in the demo: what the sample founder Maya could answer. */
  suggested_answer?: string | null
  /** Only known in a private chat between two people. */
  created_at?: string
}

export interface Conversation {
  id: string
  status: Status
  messages: Message[]
  has_more: boolean
}

export interface ChatSummary {
  id: string
  /** The user's first message, or null when they have not written yet. */
  title: string | null
  created_at: string
}

export interface Reply {
  status: Status
  message: Message
}

type ReplyEvent =
  | { type: 'text'; text: string }
  | { type: 'done'; reply: Reply }
  | { type: 'error'; error: string }

/** Read a reply that arrives as one JSON event per line. */
async function requestStream(
  path: string,
  onText: (text: string) => void,
  body?: unknown,
): Promise<Reply> {
  const response = await open(`/conversations${path}`, 'POST', body)
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  while (true) {
    const { done, value } = await reader.read().catch(() => {
      throw unreachable()
    })
    if (done) throw unreachable()
    const lines = (buffer + value).split('\n')
    buffer = lines.pop()!
    for (const line of lines) {
      const event: ReplyEvent = JSON.parse(line)
      if (event.type === 'done') return event.reply
      if (event.type === 'error') throw new ApiError(503, event.error)
      onText(event.text)
    }
  }
}

/** Starts a chat that keeps the profile, or a first interview again about a new idea. */
export const startConversation = (startOver: boolean) =>
  request<Conversation>(`/conversations${startOver ? '?start_over=true' : ''}`, 'POST')

/** The user's latest conversation, or null if they never started one. */
export const getCurrentConversation = () =>
  request<Conversation | null>('/conversations/current')

export const getChats = (before?: string) =>
  request<{ chats: ChatSummary[]; has_more: boolean }>(
    `/conversations${before ? `?before=${before}` : ''}`,
  )

export const getConversation = (id: string, before?: number) =>
  request<Conversation>(`/conversations/${id}${before ? `?before=${before}` : ''}`)

export const sendMessage = (id: string, content: string, onText: (text: string) => void) =>
  requestStream(`/${id}/messages`, onText, { content })

export const requestReply = (id: string, onText: (text: string) => void) =>
  requestStream(`/${id}/reply`, onText)

export const stopConversation = (id: string) => request<void>(`/conversations/${id}/stop`, 'POST')

/** Turn a recording into text. Nothing is sent to the agent yet. */
export const transcribe = (id: string, audio: Blob) =>
  request<{ content: string }>(`/conversations/${id}/transcription`, 'POST', audio)
