const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
// Slightly longer than the backend's slowest possible reply.
const TIMEOUT_MS = 170_000

export type Status = 'active' | 'stopped' | 'completed'

export interface Message {
  id: number
  role: 'user' | 'agent'
  content: string
}

export interface Conversation {
  id: string
  status: Status
  messages: Message[]
  has_more: boolean
}

export interface Reply {
  status: Status
  message: Message
}

type ReplyEvent =
  | { type: 'text'; text: string }
  | { type: 'done'; reply: Reply }
  | { type: 'error'; error: string }

export interface Knowledge {
  topics: {
    topic: string
    facts: string[]
    missing: string[]
    summary: string
    understanding: 'none' | 'partial' | 'enough'
  }[]
  contradictions: {
    id: number
    first_statement: string
    second_statement: string
    resolution: string | null
  }[]
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function open(path: string, method: string, body?: unknown): Promise<Response> {
  let response: Response
  try {
    response = await fetch(`${API_URL}/conversations${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch {
    throw unreachable()
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    throw new ApiError(response.status, data?.error ?? 'Something went wrong. Please try again.')
  }
  return response
}

const unreachable = () =>
  new ApiError(0, 'We could not reach Rightco. Check your connection and try again.')

async function request<T>(path: string, method = 'GET'): Promise<T> {
  const response = await open(path, method)
  return response.status === 204 ? (undefined as T) : response.json()
}

/** Read a reply that arrives as one JSON event per line. */
async function requestStream(
  path: string,
  onText: (text: string) => void,
  body?: unknown,
): Promise<Reply> {
  const response = await open(path, 'POST', body)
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

export const startConversation = () => request<Conversation>('', 'POST')

export const getConversation = (id: string, before?: number) =>
  request<Conversation>(`/${id}${before ? `?before=${before}` : ''}`)

export const getKnowledge = (id: string) => request<Knowledge>(`/${id}/knowledge`)

export const sendMessage = (id: string, content: string, onText: (text: string) => void) =>
  requestStream(`/${id}/messages`, onText, { content })

export const requestReply = (id: string, onText: (text: string) => void) =>
  requestStream(`/${id}/reply`, onText)

export const stopConversation = (id: string) => request<void>(`/${id}/stop`, 'POST')
