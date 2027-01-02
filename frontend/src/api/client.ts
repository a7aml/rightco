const API_URL = '/api'
// Slightly longer than the backend's slowest possible reply.
const TIMEOUT_MS = 170_000

export interface Session {
  access_token: string
  user: { id: string; name: string; email: string; is_admin: boolean; is_demo: boolean }
  /** The agent's answers are scripted, and nothing reaches OpenAI. */
  test_mode: boolean
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export const unreachable = () =>
  new ApiError(0, 'We could not reach Right.co. Check your connection and try again.')

// Kept only in memory, so a script injected later cannot find the token in storage.
let session: Session | null = null
let refreshing: Promise<void> | null = null
const listeners = new Set<() => void>()

export const getSession = () => session

export function setSession(next: Session | null) {
  session = next
  listeners.forEach((listener) => listener())
}

export function subscribeToSession(listener: () => void) {
  listeners.add(listener)
  return () => void listeners.delete(listener)
}

async function send(path: string, method: string, body?: unknown): Promise<Response> {
  // The backend requires the first header, which other websites cannot send.
  const headers: Record<string, string> = { 'X-Requested-With': 'rightco' }
  const isFile = body instanceof Blob
  if (body) headers['Content-Type'] = isFile ? body.type : 'application/json'
  if (session) headers.Authorization = `Bearer ${session.access_token}`
  try {
    return await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: isFile || !body ? (body as Blob | undefined) : JSON.stringify(body),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch {
    throw unreachable()
  }
}

async function check(response: Response): Promise<Response> {
  if (response.ok) return response
  const data = await response.json().catch(() => null)
  throw new ApiError(response.status, data?.error ?? 'Something went wrong. Please try again.')
}

/** Signup, login, refresh and starting a demo, which all answer with a new session. */
export async function openSession(path: string, body?: unknown) {
  const response = await check(await send(`/auth/${path}`, 'POST', body))
  setSession(await response.json())
}

/** Requests that need a new token at the same moment share one refresh. */
export function refreshSession(): Promise<void> {
  refreshing ??= openSession('refresh')
    .catch((failure) => {
      if (failure instanceof ApiError && failure.status === 401) setSession(null)
      throw failure
    })
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

export async function open(path: string, method: string, body?: unknown): Promise<Response> {
  const used = session
  const response = await send(path, method, body)
  if (response.status !== 401) return check(response)
  // The backend refuses before it saves anything, so sending again cannot repeat a message.
  if (session === used) await refreshSession()
  return check(await send(path, method, body))
}

export async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await open(path, method, body)
  return response.status === 204 ? (undefined as T) : response.json()
}
