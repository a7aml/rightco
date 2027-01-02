import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import type { Message } from './api/conversations'
import App from './App'
import {
  GREETING,
  chatIsReady,
  controlledStream,
  conversation,
  failure,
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
  await screen.findByText('Thinking. This takes a few seconds.')
  type('One more thing')

  stream.send({ type: 'text', text: 'Why bakeries?' })
  await screen.findByText('Why bakeries?')
  expect(screen.queryByText('Thinking. This takes a few seconds.')).toBeNull()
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

  const savings = await panel.findByText('You have savings.')
  expect(savings.className).toBe('learned')
  // jsdom has no animation events, so React listens for the older name here.
  const ended = new Event('webkitAnimationEnd', { bubbles: true })
  fireEvent(savings, Object.assign(ended, { animationName: 'flash' }))
  expect(savings.closest('.learned')).toBeNull()
  expect(panel.getByText('You decide fast.').tagName).toBe('P')
  expect(panel.getByText('You bake.').closest('.learned')).toBeNull()
  expect(panel.getByText('2 of 8 understood')).toBeTruthy()
  expect(panel.getByText('You will see this when we finish.')).toBeTruthy()
})

test('the panel says that it knows enough when the interview is over', async () => {
  await openChat({ [PROFILE]: () => Response.json(makeProfile('completed')) })
  await screen.findByText('Enough to start')
  expect(screen.queryByText(/of 8 understood/)).toBeNull()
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
  await screen.findByRole('button', { name: 'Notes' })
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

const CHANGE = { id: 7, topic: 'time_commitment', summary: '10 hours a week', undone: false } as const
const CHANGED: Message = { id: 2, role: 'agent', content: 'Noted.', changes: [CHANGE] }
const UNDO = 'POST /conversations/abc/profile/changes/7/undo'
const commitment = (summary: string) => () =>
  Response.json(
    makeProfile('completed', { time_commitment: { understanding: 'enough', summary } }),
  )
const changedChat = {
  'GET /conversations/current': () => conversation('completed', GREETING, CHANGED),
  [PROFILE]: commitment('10 hours a week'),
}
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const log = () => within(screen.getByRole('log'))

test('a change to the profile is shown in the chat and can be undone', async () => {
  const server = await openChat({ ...changedChat, [UNDO]: () => new Response(null, { status: 204 }) })
  log().getByText('10 hours a week')
  await screen.findByRole('button', { name: 'Undo the change to Commitment' })

  server.routes[PROFILE] = commitment('Full-time')
  click('Undo the change to Commitment')
  await log().findByText('Commitment is back to what it was')
  await within(screen.getByRole('complementary')).findByText('Full-time')
  expect(screen.queryByRole('button', { name: 'Undo the change to Commitment' })).toBeNull()
})

test('only a message or change that has just arrived moves', async () => {
  const change = { ...CHANGE, id: 8, summary: '20 hours a week' }
  const message = { id: 4, role: 'agent', content: 'Noted again.', changes: [change] }
  const stream = controlledStream()
  await openChat({ ...changedChat, 'POST /conversations/abc/messages': () => stream.response })
  type('Make it 20')
  fireEvent.click(sendButton())
  expect((await log().findByText('Make it 20')).closest('.rises')).toBeTruthy()
  stream.send({ type: 'done', reply: { status: 'completed', message } })

  const summary = await log().findByText('20 hours a week')
  expect(summary.closest('.learned')).toBeTruthy()
  expect(summary.closest('.rises')).toBeNull()
  expect(log().getByText('10 hours a week').closest('.learned')).toBeNull()
  expect(screen.getByText(GREETING.content).closest('.rises')).toBeNull()
})

test('a failed undo says so and can be tried again', async () => {
  await openChat({ ...changedChat, [UNDO]: () => failure(500, 'Not undone.') })
  fireEvent.click(await screen.findByRole('button', { name: 'Undo the change to Commitment' }))
  await screen.findByText('Not undone.')
  await screen.findByRole('button', { name: 'Undo the change to Commitment' })
})

test('a change that was replaced since has no Undo', async () => {
  await openChat({ ...changedChat, [PROFILE]: commitment('Full-time') })
  await within(screen.getByRole('complementary')).findByText('Full-time')
  expect(screen.queryByRole('button', { name: 'Undo the change to Commitment' })).toBeNull()
})

test('a finished chat still takes messages and links to the profile', async () => {
  await openChat(changedChat)
  await screen.findByRole('button', { name: 'See your profile' })
  type('change my commitment')
  expect(sendButton().disabled).toBe(false)
})

test('a new chat opens in the message box and keeps the unsent text', async () => {
  const welcome: Message = { id: 9, role: 'agent', content: 'Welcome back.' }
  await openChat({
    'POST /conversations': () =>
      Response.json({ id: 'new', status: 'completed', messages: [welcome], has_more: false }),
    'GET /conversations/new/profile': commitment('Full-time'),
  })
  type('Not sent yet')
  click('New chat')
  await screen.findByText('Welcome back.')
  expect(screen.queryByText(GREETING.content)).toBeNull()
  await waitFor(() => expect(document.activeElement).toBe(input()))
  expect(input().value).toBe('Not sent yet')
})

test('a new chat that fails keeps the current one', async () => {
  await openChat({ 'POST /conversations': () => failure(429, 'Too many.') })
  click('New chat')
  await screen.findByText('Too many.')
  expect(screen.getByText(GREETING.content)).toBeTruthy()
})

test('past chats can be read but not changed', async () => {
  const created_at = '2026-05-04T10:00:00Z'
  const old: Message[] = [{ id: 1, role: 'user', content: 'My old plan' }]
  const server = await openChat({
    'GET /conversations': () => failure(500, 'No list.'),
    'GET /conversations/old': () =>
      Response.json({ id: 'old', status: 'active', messages: old, has_more: false }),
  })
  type('Not sent yet')
  click('Past chats')
  await screen.findByText('No list.')
  server.routes['GET /conversations'] = () =>
    Response.json({
      chats: [
        { id: 'abc', title: null, created_at },
        { id: 'old', title: 'My old plan', created_at },
      ],
      has_more: false,
    })
  click('Try again')
  fireEvent.click(await screen.findByRole('button', { name: /My old plan.*May 4, 2026/ }))
  await screen.findByText('This is an older chat, so you can only read it.')
  expect(log().getByText('My old plan')).toBeTruthy()
  expect(screen.queryByLabelText('Your message')).toBeNull()
  // The last message is the user's, but opening it here must never ask for a paid answer.
  expect(server.calls).not.toContain('POST /conversations/old/reply')

  click('Back to your current chat')
  expect(input().value).toBe('Not sent yet')
})

test('the panel can be hidden, and stays hidden', async () => {
  await openChat()
  click('Hide')
  expect(screen.queryByRole('complementary')).toBeNull()
  expect(localStorage.getItem('panel')).toBe('hidden')
  click('What I understand')
  expect(screen.getByRole('complementary')).toBeTruthy()
})

test('closing the page with unsent text asks first', async () => {
  await openChat()
  const leave = () => !window.dispatchEvent(new Event('beforeunload', { cancelable: true }))
  expect(leave()).toBe(false)
  type('Not sent yet')
  expect(leave()).toBe(true)
})

test('the first chat offers a Sample message, which is sent only by the user', async () => {
  const server = await openChat()
  click('Use the Sample message')
  expect(input().value).toMatch(/^I have an idea: a stock app for small cafes/)
  expect(screen.queryByRole('button', { name: 'Use the Sample message' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'New idea' })).toBeNull()
  expect(server.calls).not.toContain('POST /conversations/abc/messages')
})

test('starting with a new idea asks first', async () => {
  const server = await openChat({
    'GET /conversations/current': () => conversation('completed', GREETING),
    [PROFILE]: () =>
      Response.json(makeProfile('completed', { story: { understanding: 'enough', summary: 'x' } })),
  })
  fireEvent.click(await screen.findByRole('button', { name: 'New idea' }))
  expect(server.calls).not.toContain('POST /conversations')
  server.routes['POST /conversations'] = () =>
    conversation('active', { id: 7, role: 'agent', content: 'A fresh start' })
  click('Start again')
  await screen.findByText('A fresh start')
  expect(screen.queryByRole('button', { name: 'Start again' })).toBeNull()
})
