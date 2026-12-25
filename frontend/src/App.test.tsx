import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'
import { GREETING, controlledStream, conversation, mockServer, resetBrowser } from './testServer'

const UNANSWERED = { id: 2, role: 'user' as const, content: 'A bakery app' }
const ANSWER = { id: 3, role: 'agent' as const, content: 'Why bakeries?' }

afterEach(cleanup)

const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))

test('a new visitor starts a conversation', async () => {
  resetBrowser()
  const { calls } = mockServer({ 'POST /conversations': () => conversation('active', GREETING) })
  render(<App />)
  expect(calls).toEqual([])
  click('Start talking')
  await screen.findByText(GREETING.content)
  expect(calls[0]).toBe('POST /conversations')
  expect(location.hash).toBe('#chat')
})

test('a returning visitor continues, and only an open chat asks the agent to answer', async () => {
  resetBrowser({ saved: true })
  const stream = controlledStream()
  const { calls } = mockServer({
    'GET /conversations/abc': () => conversation('active', GREETING, UNANSWERED),
    'POST /conversations/abc/reply': () => stream.response,
  })
  render(<App />)
  await new Promise((resolve) => setTimeout(resolve, 50))
  expect(calls).toEqual(['GET /conversations/abc'])
  click('Continue')
  stream.send({ type: 'done', reply: { status: 'active', message: ANSWER } })
  await screen.findByText(ANSWER.content)
  expect(calls.filter((call) => call.startsWith('POST'))).toEqual(['POST /conversations/abc/reply'])
})

test('a failed start can be tried again', async () => {
  resetBrowser()
  const server = mockServer({
    'POST /conversations': () => Response.json({ error: 'Please wait.' }, { status: 429 }),
  })
  render(<App />)
  click('Start talking')
  await screen.findByText('Please wait.')
  server.routes['POST /conversations'] = () => conversation('active', GREETING)
  click('Try again')
  await screen.findByText(GREETING.content)
})

test('a conversation that no longer exists returns to the main page', async () => {
  resetBrowser({ saved: true, hash: '#chat' })
  mockServer({
    'GET /conversations/abc': () => Response.json({ error: 'Not found' }, { status: 404 }),
  })
  render(<App />)
  await screen.findByRole('button', { name: 'Start talking' })
})

test('a finished conversation leads to the profile', async () => {
  resetBrowser({ saved: true })
  mockServer({ 'GET /conversations/abc': () => conversation('completed', GREETING) })
  render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'See your profile' }))
  expect(location.hash).toBe('#profile')
})
