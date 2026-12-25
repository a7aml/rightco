import { vi } from 'vitest'
import { TOPIC_LABELS } from './api/profile'
import type { Profile, ProfileTopic, TopicName } from './api/profile'
import type { Message, Status } from './api/conversations'

type Handler = (body: unknown) => Response | Promise<Response>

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

/** Stands in for the backend. Routes are written as "GET /conversations/abc". */
export function mockServer(routes: Record<string, Handler>) {
  const calls: string[] = []
  const all: Record<string, Handler> = {
    'GET /conversations/abc/profile': () => Response.json(makeProfile('active')),
    ...routes,
  }
  vi.stubGlobal('fetch', async (url: string, init: RequestInit) => {
    const call = `${init.method} ${new URL(url).pathname}`
    calls.push(call)
    if (!all[call]) throw new Error(`Unexpected request: ${call}`)
    return all[call](init.body ? JSON.parse(init.body as string) : undefined)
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

export function resetBrowser({ wide = true, hash = '', saved = false } = {}) {
  localStorage.clear()
  if (saved) localStorage.setItem('rightco-conversation-id', 'abc')
  history.replaceState(null, '', `/${hash}`)
  vi.stubGlobal('matchMedia', () => ({
    matches: wide,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}
