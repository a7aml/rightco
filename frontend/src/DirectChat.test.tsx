import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'
import { GREETING, conversation, failure, mockServer, resetBrowser } from './testServer'

const CHAT = 'GET /connections/c1/messages'
const SEND = 'POST /connections/c1/messages'
const connection = {
  id: 'c1',
  person: { id: 'p1', name: 'Sara Mock', is_mock: true },
  sent_by_me: true,
  status: 'accepted',
  introduction: 'Hello from the agent.',
  project: 'You sell ovens.',
  interview_id: null,
  result: null,
}
const theirs = { id: 1, is_mine: false, content: 'Hi, partner' }
const page = (messages: object[], has_more = false) => Response.json({ messages, has_more })

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

function openConnections(routes: Parameters<typeof mockServer>[0] = {}, status = 'accepted') {
  resetBrowser({ hash: '#connections' })
  const server = mockServer({
    'GET /conversations/current': () => conversation('completed', GREETING),
    'GET /cofounders': () =>
      Response.json({ suggestions: [], connections: [{ ...connection, status }] }),
    [CHAT]: () => page([theirs]),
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
  openConnections({
    [SEND]: (body) => {
      bodies.push(body)
      return Response.json({ id: 2, is_mine: true, content: 'Hello Sara' }, { status: 201 })
    },
  })
  await click('Chat with Sara Mock')
  await screen.findByText('Hi, partner')
  screen.getByText('Sara Mock')
  expect(screen.queryByText('Rightco', { selector: '.name' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Talk instead of typing' })).toBeNull()
  await sendMessage('Hello Sara')
  await screen.findByText('Hello Sara', { selector: '.message p' })
  expect(input().value).toBe('')
  expect(bodies).toEqual([{ content: 'Hello Sara' }])
  await click('Back to all people')
  await screen.findByRole('button', { name: 'Chat with Sara Mock' })
})

test('a new message appears without a refresh', async () => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] })
  const server = openConnections()
  await click('Chat with Sara Mock')
  await screen.findByText('Hi, partner')
  server.routes[CHAT] = () => page([theirs, { id: 3, is_mine: false, content: 'Are you there?' }])
  await vi.advanceTimersByTimeAsync(4000)
  await screen.findByText('Are you there?')
  expect(screen.getAllByText('Hi, partner')).toHaveLength(1)
})

test('a message that was not sent stays in the box', async () => {
  openConnections({ [SEND]: () => failure(429, 'Please wait.') })
  await click('Chat with Sara Mock')
  await screen.findByText('Hi, partner')
  await sendMessage('Hello Sara')
  await screen.findByText('Please wait.')
  await waitFor(() => expect(input().value).toBe('Hello Sara'))
})

test('older messages load above the newer ones', async () => {
  const server = openConnections({ [CHAT]: () => page([{ ...theirs, id: 5 }], true) })
  await click('Chat with Sara Mock')
  await screen.findByText('Hi, partner')
  server.routes[CHAT] = () => page([{ id: 2, is_mine: true, content: 'The first one' }])
  await click('Show earlier messages')
  await screen.findByText('The first one')
  const texts = [...document.querySelectorAll('.message p')].map((p) => p.textContent)
  expect(texts).toEqual(['The first one', 'Hi, partner'])
  expect(screen.queryByRole('button', { name: 'Show earlier messages' })).toBeNull()
})

test('a chat that does not open can be tried again', async () => {
  const server = openConnections({ [CHAT]: () => failure(500, 'Not now.') })
  await click('Chat with Sara Mock')
  await screen.findByText('Not now.')
  server.routes[CHAT] = () => page([])
  await click('Try again')
  await screen.findByText(/Only you and Sara Mock can read this chat/)
})

test('there is no chat before they are co-founders', async () => {
  openConnections({}, 'interviewed')
  await screen.findByRole('button', { name: 'Open Sara Mock' })
  expect(screen.queryByRole('button', { name: 'Chat with Sara Mock' })).toBeNull()
})

test('a message is never treated as HTML', async () => {
  const attack = '<img src=x onerror=alert(1)>'
  openConnections({ [CHAT]: () => page([{ ...theirs, content: attack }]) })
  await click('Chat with Sara Mock')
  await screen.findByText(attack)
  expect(document.querySelector('img[src="x"]')).toBeNull()
})
