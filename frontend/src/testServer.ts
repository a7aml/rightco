import { configure, screen, waitFor } from '@testing-library/react'
import { vi } from 'vitest'
import { setSession } from './api/client'
import { TOPIC_LABELS } from './api/profile'
import type { Profile, ProfileTopic, TopicName } from './api/profile'
import type { Message, Status } from './api/conversations'

// A busy computer can take longer than the default second.
configure({ asyncUtilTimeout: 5000 })

type Handler = (body: unknown, headers: Record<string, string>) => Response | Promise<Response>

export const GREETING: Message = { id: 1, role: 'agent', content: 'What are you working on?' }

export const conversation = (status: Status, ...messages: Message[]) =>
  Response.json({ id: 'abc', status, messages, has_more: false })

export function makeProfile(
  status: Status,
  changes: Partial<Record<TopicName, Partial<ProfileTopic>>> = {},
): Profile {
  const names: TopicName[] = ['stated_need', ...TOPIC_LABELS.map(([name]) => name)]
  const empty = { understanding: 'none' as const, summary: '' }
  return {
    status,
    confirmed: false,
    topics: names.map((topic) => ({ topic, ...empty, ...changes[topic] })),
  }
}

export const session = (token = 'token', id = 'mock-user', testMode = false, isAdmin = false) =>
  Response.json({
    access_token: token,
    user: { id, name: 'Mock Person', email: 'mock@example.com', is_admin: isAdmin, is_demo: false },
    test_mode: testMode,
  })

export const failure = (status: number, error: string) => Response.json({ error }, { status })

/** Stands in for the backend, with a logged-in user unless a route says otherwise. */
export function mockServer(routes: Record<string, Handler>) {
  const calls: string[] = []
  const all: Record<string, Handler> = {
    'POST /auth/refresh': () => session(),
    'GET /conversations/abc/profile': () => Response.json(makeProfile('active')),
    'GET /chats': () => Response.json([]),
    'GET /cofounders': () => Response.json({ suggestions: [], connections: [] }),
    'GET /reports': () => Response.json([]),
    ...routes,
  }
  vi.stubGlobal('fetch', async (url: string, init: RequestInit) => {
    const call = `${init.method} ${new URL(url, location.origin).pathname.replace(/^\/api/, '')}`
    calls.push(call)
    if (!all[call]) throw new Error(`Unexpected request: ${call}`)
    const body = typeof init.body === 'string' ? JSON.parse(init.body) : init.body
    return all[call](body, init.headers as Record<string, string>)
  })
  return { calls, routes: all }
}

/** A reply stream the test controls event by event. */
export function controlledStream() {
  const encoder = new TextEncoder()
  let controller: ReadableStreamDefaultController
  const body = new ReadableStream({ start: (c) => void (controller = c) })
  return {
    response: new Response(body),
    send: (event: object) => controller.enqueue(encoder.encode(`${JSON.stringify(event)}\n`)),
  }
}

/** Typing in the same instant as the messages appear is lost in jsdom, so wait for the chat. */
export async function chatIsReady() {
  const voice = await screen.findByRole<HTMLButtonElement>('button', {
    name: 'Talk instead of typing',
  })
  await waitFor(() => {
    if (voice.disabled) throw new Error('The chat is still loading')
  })
}

export function resetBrowser({ wide = true, hash = '' } = {}) {
  setSession(null)
  localStorage.clear()
  sessionStorage.clear()
  // New versions of Chrome return a promise, which a React effect must not return.
  vi.stubGlobal('scrollTo', () => Promise.resolve())
  // The test browser has no layout and no dialogs.
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    },
  )
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  history.replaceState(null, '', `/${hash}`)
  vi.stubGlobal('matchMedia', () => ({
    matches: wide,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}
