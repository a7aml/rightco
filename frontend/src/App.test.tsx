import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'

const GREETING = { id: 1, role: 'agent', content: 'What are you working on?' }
const UNANSWERED = { id: 2, role: 'user', content: 'A bakery app' }
const ANSWER = { id: 3, role: 'agent', content: 'Why bakeries?' }

const server = vi.fn<(method: string, path: string) => Response>()

const conversation = (...messages: object[]) =>
  Response.json({ id: 'abc', status: 'active', messages, has_more: false })

const calls = () => server.mock.calls.map(([method, path]) => `${method} ${path}`)

beforeEach(() => {
  localStorage.clear()
  history.replaceState(null, '', '/')
  server.mockReset()
  Element.prototype.scrollIntoView = () => {}
  vi.stubGlobal('fetch', async (url: string, init: RequestInit) =>
    server(init.method!, new URL(url).pathname),
  )
})

afterEach(cleanup)

const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))

test('a new visitor starts a conversation', async () => {
  server.mockImplementation(() => conversation(GREETING))
  render(<App />)
  expect(calls()).toEqual([])
  click('Start talking')
  await screen.findByText(GREETING.content)
  expect(calls()).toEqual(['POST /conversations'])
  expect(location.hash).toBe('#chat')
})

test('a returning visitor continues the same conversation', async () => {
  localStorage.setItem('rightco-conversation-id', 'abc')
  server.mockImplementation(() => conversation(GREETING))
  render(<App />)
  click('Continue')
  await screen.findByText(GREETING.content)
  expect(calls()).toEqual(['GET /conversations/abc'])
})

test('an unanswered message is only sent to the agent once the chat is open', async () => {
  localStorage.setItem('rightco-conversation-id', 'abc')
  const done = JSON.stringify({ type: 'done', reply: { status: 'active', message: ANSWER } })
  server.mockImplementation((method) =>
    method === 'GET' ? conversation(GREETING, UNANSWERED) : new Response(`${done}\n`),
  )
  render(<App />)
  await new Promise((resolve) => setTimeout(resolve, 50))
  expect(calls()).toEqual(['GET /conversations/abc'])
  click('Continue')
  await screen.findByText(ANSWER.content)
  expect(calls()).toEqual(['GET /conversations/abc', 'POST /conversations/abc/reply'])
})

test('a failed start can be tried again', async () => {
  server.mockImplementationOnce(() => Response.json({ error: 'Please wait.' }, { status: 429 }))
  server.mockImplementation(() => conversation(GREETING))
  render(<App />)
  click('Start talking')
  await screen.findByText('Please wait.')
  click('Try again')
  await screen.findByText(GREETING.content)
})

test('a conversation that no longer exists returns to the main page', async () => {
  localStorage.setItem('rightco-conversation-id', 'abc')
  history.replaceState(null, '', '/#chat')
  server.mockImplementation(() => Response.json({ error: 'Not found' }, { status: 404 }))
  render(<App />)
  await screen.findByRole('button', { name: 'Start talking' })
})
