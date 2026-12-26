import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'
import {
  GREETING,
  chatIsReady,
  controlledStream,
  conversation,
  makeProfile,
  mockServer,
  resetBrowser,
  session,
} from './testServer'

const PROFILE = 'GET /conversations/abc/profile'

afterEach(cleanup)

async function openChat(routes: Parameters<typeof mockServer>[0] = {}, wide = true) {
  resetBrowser({ hash: '#chat', wide })
  const server = mockServer({
    'GET /conversations/current': () => conversation('active', GREETING),
    ...routes,
  })
  render(<App />)
  await screen.findByText(GREETING.content)
  await chatIsReady()
  return server
}

const input = () => screen.getByLabelText('Your message') as HTMLTextAreaElement
const sendButton = () => screen.getByRole('button', { name: 'Send' }) as HTMLButtonElement
const type = (value: string) => fireEvent.change(input(), { target: { value } })

test('only Send is locked while the agent answers and saves its notes', async () => {
  const stream = controlledStream()
  await openChat({ 'POST /conversations/abc/messages': () => stream.response })
  type('A bakery app')
  fireEvent.click(sendButton())
  await screen.findByText('is thinking')
  type('One more thing')

  stream.send({ type: 'text', text: 'Why bakeries?' })
  await screen.findByText('Why bakeries?')
  expect(screen.queryByText('is thinking')).toBeNull()
  expect(input().disabled).toBe(false)
  expect(input().value).toBe('One more thing')
  expect(sendButton().disabled).toBe(true)

  const message = { id: 3, role: 'agent', content: 'Why bakeries?' }
  stream.send({ type: 'done', reply: { status: 'active', message } })
  await waitFor(() => expect(sendButton().disabled).toBe(false))
  expect(input().value).toBe('One more thing')
})

test('the panel shows eight topics and marks only what is new', async () => {
  const stream = controlledStream()
  const server = await openChat({
    'POST /conversations/abc/messages': () => stream.response,
    [PROFILE]: () =>
      Response.json(
        makeProfile('active', { story: { understanding: 'enough', summary: 'You bake.' } }),
      ),
  })
  const panel = within(screen.getByRole('complementary'))
  const story = await panel.findByText('You bake.')
  expect(panel.getAllByRole('listitem')).toHaveLength(8)
  expect(story.tagName).toBe('MARK')
  expect(story.closest('.learned')).toBeNull()

  server.routes[PROFILE] = () =>
    Response.json(
      makeProfile('active', {
        story: { understanding: 'enough', summary: 'You bake.' },
        money_and_equity: { understanding: 'enough', summary: 'You have savings.' },
        working_style: { understanding: 'partial', summary: 'You decide fast.' },
        real_need: { understanding: 'partial', summary: '' },
      }),
    )
  type('Hello')
  fireEvent.click(sendButton())
  const message = { id: 3, role: 'agent', content: 'And then?' }
  stream.send({ type: 'done', reply: { status: 'active', message } })

  expect((await panel.findByText('You have savings.')).closest('.learned')).not.toBeNull()
  expect(panel.getByText('You decide fast.').tagName).toBe('P')
  expect(panel.getByText('You bake.').closest('.learned')).toBeNull()
  expect(panel.getByText('2 of 8 understood')).toBeTruthy()
  expect(panel.getByText('You will see this when we finish.')).toBeTruthy()
})

test('a failed panel keeps the chat usable and can be tried again', async () => {
  const server = await openChat({
    [PROFILE]: () => Response.json({ error: 'No panel.' }, { status: 500 }),
  })
  await screen.findByText('No panel.')
  type('Still typing')
  expect(sendButton().disabled).toBe(false)
  server.routes[PROFILE] = () => Response.json(makeProfile('active'))
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
  await screen.findByText('This fills in as you talk.')
  expect(screen.queryByText('No panel.')).toBeNull()
})

test('on phones the panel is behind a button', async () => {
  await openChat({}, false)
  expect(screen.queryByRole('complementary')).toBeNull()
  await screen.findByRole('button', { name: 'What I understand (0 of 8)' })
})

test('messages are shown as text, never as HTML', async () => {
  const attack = '<img src=x onerror=alert(1)>'
  await openChat({
    'GET /conversations/current': () =>
      conversation('active', GREETING, { id: 2, role: 'agent', content: attack }),
  })
  expect(screen.getByText(attack)).toBeTruthy()
  expect(document.querySelector('img')).toBeNull()
})

test.each([true, false])('the test mode label follows the backend: %s', async (testMode) => {
  await openChat({ 'POST /auth/refresh': () => session('token', 'mock-user', testMode) })
  expect(screen.queryByText('Test mode') !== null).toBe(testMode)
})
