import { StrictMode } from 'react'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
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

const click = async (name: string) =>
  fireEvent.click(await screen.findByRole('button', { name }))
const link = (name: string) => screen.findByRole('link', { name })

test('a new user lands in the chat, and exactly one conversation starts', async () => {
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
  await screen.findByText(GREETING.content)
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByLabelText('Your message')),
  )
  expect(calls.filter((call) => call === START)).toHaveLength(1)
  expect(location.hash).toBe('#chat')
})

test('a returning user continues, and only an open chat asks the agent to answer', async () => {
  resetBrowser({ hash: '#profile' })
  const stream = controlledStream()
  const { calls } = mockServer({
    [CURRENT]: () => conversation('active', GREETING, UNANSWERED),
    'POST /conversations/abc/reply': () => stream.response,
  })
  render(<App />)
  fireEvent.click(await link('Connections'))
  await screen.findByRole('heading', { name: 'Connections' })
  expect(calls.filter((call) => call.endsWith('/reply'))).toHaveLength(0)
  fireEvent.click(await link('Right.co AI'))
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

test('a finished conversation leads to the profile, and a new chat can follow', async () => {
  resetBrowser()
  mockServer({
    [CURRENT]: () => conversation('completed', UNANSWERED, ANSWER),
    [START]: () => conversation('active', GREETING),
  })
  render(<App />)
  await click('See your profile')
  expect(location.hash).toBe('#profile')
  fireEvent.click(await link('Right.co AI'))
  await click('New chat')
  await screen.findByText(GREETING.content)
  expect(screen.queryByText(ANSWER.content)).toBeNull()
})

test('the sidebar shows the current page and remembers that it was collapsed', async () => {
  resetBrowser({ hash: '#chat' })
  mockServer({ [CURRENT]: () => conversation('active', GREETING) })
  const { unmount } = render(<App />)
  expect((await link('Right.co AI')).getAttribute('aria-current')).toBe('page')
  screen.getByText('Mock Person')
  fireEvent.click(await link('Profile'))
  await waitFor(async () => expect((await link('Profile')).getAttribute('aria-current')).toBe('page'))
  expect((await link('Right.co AI')).getAttribute('aria-current')).toBeNull()

  await click('Collapse the sidebar')
  unmount()
  render(<App />)
  await screen.findByRole('button', { name: 'Expand the sidebar' })
  await link('Connections')
})

test('on phones the pages are in a menu, and the main button stays outside it', async () => {
  resetBrowser({ hash: '#chat', wide: false })
  mockServer({ [CURRENT]: () => conversation('active', GREETING) })
  render(<App />)
  const bar = within(await screen.findByRole('banner'))
  bar.getByRole('button', { name: 'Open the menu' })
  bar.getByRole('link', { name: 'Find a co-founder' })
  expect(screen.queryByRole('link', { name: 'Profile' })).toBeNull()
})
