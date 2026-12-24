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

async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_URL}/conversations${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch {
    throw new ApiError(0, 'We could not reach Rightco. Check your connection and try again.')
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    throw new ApiError(response.status, data?.error ?? 'Something went wrong. Please try again.')
  }
  return response.status === 204 ? (undefined as T) : response.json()
}

export const startConversation = () => request<Conversation>('', 'POST')

export const getConversation = (id: string, before?: number) =>
  request<Conversation>(`/${id}${before ? `?before=${before}` : ''}`)

export const getKnowledge = (id: string) => request<Knowledge>(`/${id}/knowledge`)

export const sendMessage = (id: string, content: string) =>
  request<Reply>(`/${id}/messages`, 'POST', { content })

export const requestReply = (id: string) => request<Reply>(`/${id}/reply`, 'POST')

export const stopConversation = (id: string) => request<void>(`/${id}/stop`, 'POST')
