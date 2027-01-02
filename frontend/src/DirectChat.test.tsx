import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'
import { GREETING, conversation, failure, mockServer, resetBrowser } from './testServer'

const CHAT = 'GET /connections/c1/messages'
const SEND = 'POST /connections/c1/messages'
const connection = {
  id: 'c1',
  person: { id: 'p1', name: 'Person A', is_mock: true, experience: null },
  sent_by_me: true,
  status: 'accepted',
  introduction: 'Hello.',
  user_brings: null,
  person_brings: null,
  project: 'Person A sells ovens.',
  is_updating: false,
  interview_id: null,
  result: null,
  i_said_yes: false,
  answers_itself: false,
}
const created_at = new Date().toISOString()
const theirs = { id: 1, is_mine: false, content: 'Hi, partner', created_at }
const chat = { connection_id: 'c1', person: connection.person, last_message: theirs, unread: 2 }
const READ = 'POST /connections/c1/messages/read'
const page = (messages: object[], has_more = false) => Response.json({ messages, has_more })

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

function openChat(routes: Parameters<typeof mockServer>[0] = {}, hash = '#chats/c1', wide = true) {
  resetBrowser({ hash, wide })
  const server = mockServer({
    'GET /conversations/current': () => conversation('completed', GREETING),
    'GET /cofounders': () =>
      Response.json({ suggestions: [], connections: [connection] }),
    'GET /chats': () => Response.json([chat]),
    [CHAT]: () => page([theirs]),
    [READ]: () => new Response(null, { status: 204 }),
    ...routes,
  })
  render(<App />)
  return server
}

const click = async (name: string) => fireEvent.click(await screen.findByRole('button', { name }))
const input = () => screen.getByLabelText<HTMLTextAreaElement>('Your message')

async function sendMessage(value: string) {
  fireEvent.change(input(), { target: { value } })
  await click('Send')
}

test('co-founders can read and send messages', async () => {
  const bodies: unknown[] = []
  openChat({
    [SEND]: (body) => {
      bodies.push(body)
      return Response.json({ id: 2, is_mine: true, content: 'Hello Person A', created_at }, { status: 201 })
    },
  })
  await screen.findByText('Hi, partner', { selector: 'p' })
  expect(screen.queryByText('Right.co', { selector: '.message .name' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Talk instead of typing' })).toBeNull()
  await sendMessage('Hello Person A')
  await screen.findByText('Hello Person A', { selector: '.message p' })
  expect(input().value).toBe('')
  expect(bodies).toEqual([{ content: 'Hello Person A' }])
})

test('a new message appears without a refresh', async () => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] })
  const server = openChat()
  await screen.findByText('Hi, partner', { selector: 'p' })
  server.routes[CHAT] = () => page([theirs, { id: 3, is_mine: false, content: 'Are you there?', created_at }])
  await vi.advanceTimersByTimeAsync(4000)
  await screen.findByText('Are you there?')
  expect(screen.getAllByText('Hi, partner', { selector: 'p' })).toHaveLength(1)
})

test('a message that was not sent stays in the box', async () => {
  const server = openChat({ [SEND]: () => failure(429, 'Please wait.') })
  await screen.findByText('Hi, partner', { selector: 'p' })
  await sendMessage('Hello Person A')
  await screen.findByText('Please wait.')
  await waitFor(() => expect(input().value).toBe('Hello Person A'))
  server.routes[SEND] = () =>
    Response.json({ id: 2, is_mine: true, content: 'Hello Person A', created_at }, { status: 201 })
  await click('Try again')
  await screen.findByText('Hello Person A', { selector: '.message p' })
  await screen.findByRole('button', { name: 'Send' })
})

test('older messages load above the newer ones', async () => {
  const server = openChat({ [CHAT]: () => page([{ ...theirs, id: 5 }], true) })
  await screen.findByText('Hi, partner', { selector: 'p' })
  server.routes[CHAT] = () => page([{ id: 2, is_mine: true, content: 'The first one', created_at }])
  await click('Show earlier messages')
  await screen.findByText('The first one')
  const texts = [...document.querySelectorAll('.message p')].map((p) => p.textContent)
  expect(texts).toEqual(['The first one', 'Hi, partner'])
  expect(screen.queryByRole('button', { name: 'Show earlier messages' })).toBeNull()
})

test('a chat that does not open can be tried again', async () => {
  const server = openChat({ [CHAT]: () => failure(500, 'Not now.') })
  await screen.findByText('Not now.')
  server.routes[CHAT] = () => page([])
  await click('Try again')
  await screen.findByText('Say hello to Person A')
})

test('the list shows the last message, and reading a chat clears its count', async () => {
  const read: unknown[] = []
  const server = openChat(
    {
      [READ]: (body) => {
        read.push(body)
        server.routes['GET /chats'] = () => Response.json([{ ...chat, unread: 0 }])
        return new Response(null, { status: 204 })
      },
    },
    '#profile',
  )
  const link = await screen.findByRole('link', { name: /^Chats ?2 unread$/ })
  fireEvent.click(link)
  await waitFor(() => expect(read).toEqual([{ message_id: 1 }]))
  await screen.findByRole('link', { name: 'Chats' })
  const row = document.querySelector('.chat-rows a')!
  expect(row.textContent).toContain('Person A')
  expect(row.textContent).toContain('Hi, partner')
  expect(row.getAttribute('href')).toBe('#chats/c1')
})

test('phones show the list first and one chat at a time', async () => {
  const server = openChat({}, '#chats', false)
  await screen.findByText('Hi, partner')
  expect(server.calls).not.toContain(CHAT)
  fireEvent.click(document.querySelector('.chat-rows a')!)
  await screen.findByLabelText('Your message')
  expect(location.hash).toBe('#chats/c1')
  fireEvent.click(screen.getByRole('link', { name: 'Back to all chats' }))
  await waitFor(() => expect(screen.queryByLabelText('Your message')).toBeNull())
})

test('the chat links to the details of the connection', async () => {
  openChat()
  await screen.findByLabelText('Your message')
  const details = screen.getByRole('link', { name: 'See details' })
  expect(details.getAttribute('href')).toBe('#connections/p1')
})

test('without a co-founder there are no chats, and a wrong link says so', async () => {
  const server = openChat({ 'GET /chats': () => Response.json([]) }, '#chats/other')
  await screen.findByText('We could not find this chat')
  expect(server.calls.some((call) => call.includes('/messages'))).toBe(false)
  fireEvent.click(screen.getByRole('link', { name: 'See all chats' }))
  await screen.findByText('No chats yet')
})

test('a message is never treated as HTML', async () => {
  const attack = '<img src=x onerror=alert(1)>'
  openChat({ [CHAT]: () => page([{ ...theirs, content: attack }]) })
  await screen.findByText(attack, { selector: 'p' })
  expect(document.querySelector('img[src="x"]')).toBeNull()
})
