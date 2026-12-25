import { StrictMode } from 'react'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'
import {
  GREETING,
  controlledStream,
  conversation,
  failure,
  mockServer,
  resetBrowser,
} from './testServer'

const CURRENT = 'GET /conversations/current'
const START = 'POST /conversations'
const UNANSWERED = { id: 2, role: 'user' as const, content: 'A bakery app' }
const ANSWER = { id: 3, role: 'agent' as const, content: 'Why bakeries?' }
const nothing = () => Response.json(null)

afterEach(cleanup)

/** The main page repeats its main button at the bottom, so this takes the first. */
const find = async (name: string) =>
  (await screen.findAllByRole<HTMLButtonElement>('button', { name }))[0]
const click = async (name: string) => fireEvent.click(await find(name))

test('a logged-in user without a conversation starts exactly one', async () => {
  resetBrowser()
  const { calls } = mockServer({
    [CURRENT]: nothing,
    [START]: () => conversation('active', GREETING),
  })
  render(
    <StrictMode>
      <App />
    </StrictMode>,
  )
  await screen.findByText('Log out')
  await waitFor(async () => expect((await find('Start talking')).disabled).toBe(false))
  expect(calls).not.toContain(START)
  await click('Start talking')
  await screen.findByText(GREETING.content)
  expect(calls.filter((call) => call === START)).toHaveLength(1)
  expect(location.hash).toBe('#chat')
})

test('a returning user continues, and only an open chat asks the agent to answer', async () => {
  resetBrowser()
  const stream = controlledStream()
  const { calls } = mockServer({
    [CURRENT]: () => conversation('active', GREETING, UNANSWERED),
    'POST /conversations/abc/reply': () => stream.response,
  })
  render(<App />)
  await find('Continue')
  expect(calls).toEqual(['POST /auth/refresh', CURRENT])
  await click('Continue')
  stream.send({ type: 'done', reply: { status: 'active', message: ANSWER } })
  await screen.findByText(ANSWER.content)
  expect(calls.filter((call) => call.endsWith('/reply'))).toHaveLength(1)
})

test('a failed start can be tried again', async () => {
  resetBrowser({ hash: '#chat' })
  const server = mockServer({ [CURRENT]: nothing, [START]: () => failure(429, 'Please wait.') })
  render(<App />)
  await screen.findByText('Please wait.')
  server.routes[START] = () => conversation('active', GREETING)
  await click('Try again')
  await screen.findByText(GREETING.content)
})

test('a finished conversation leads to the profile, and can be started over', async () => {
  resetBrowser()
  mockServer({
    [CURRENT]: () => conversation('completed', UNANSWERED, ANSWER),
    [START]: () => conversation('active', GREETING),
  })
  render(<App />)
  await click('See your profile')
  expect(location.hash).toBe('#profile')
  await click('Start a new conversation')
  await screen.findByText(GREETING.content)
  expect(location.hash).toBe('#chat')
  expect(screen.queryByText(ANSWER.content)).toBeNull()
})
