import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'
import type { Connection } from './api/cofounders'
import { findProgress } from './demo'
import { GREETING, conversation, failure, makeProfile, mockServer, resetBrowser, session } from './testServer'

const DEMO = 'POST /auth/demo'
const REFRESH = 'POST /auth/refresh'
const ANSWER = 'I have an idea: a stock app for small cafes.'
const QUESTION = { ...GREETING, suggested_answer: ANSWER }
const loggedOut = () => failure(401, 'Please log in again.')
const nobody = () => Response.json({ suggestions: [], connections: [] })

async function demoSession(id = 'maya') {
  const body = await session('token', id).json()
  return Response.json({ ...body, user: { ...body.user, name: 'Maya', is_demo: true } })
}

const connection = (changes: Partial<Connection>): Connection => ({
  id: 'c1',
  person: { id: 'p1', name: 'Person E', is_mock: true, experience: null },
  sent_by_me: true,
  status: 'accepted',
  introduction: 'Hi',
  user_brings: null,
  person_brings: null,
  project: null,
  is_updating: false,
  interview_id: null,
  result: null,
  i_said_yes: true,
  answers_itself: false,
  ...changes,
})

function openDemo(routes: Parameters<typeof mockServer>[0] = {}) {
  resetBrowser()
  history.replaceState(null, '', '/demo')
  return mockServer({
    [REFRESH]: loggedOut,
    [DEMO]: () => demoSession(),
    'GET /conversations/current': () => conversation('active', QUESTION),
    'GET /cofounders': nobody,
    ...routes,
  })
}

afterEach(cleanup)

test('the demo opens without a form, and one click writes the answer of Maya', async () => {
  const { calls } = openDemo()
  render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Use Maya’s answer' }))
  expect(screen.getByLabelText<HTMLTextAreaElement>('Your message').value).toBe(ANSWER)
  expect(calls.filter((call) => call === DEMO)).toHaveLength(1)
  screen.getByText('Step 1 of 5: Interview')
  screen.getByText(/Please do not write private information/)
})

test('a refresh continues the demo, and a new tab starts another one', async () => {
  const { calls } = openDemo({ [REFRESH]: () => demoSession() })
  sessionStorage.setItem('rightco-demo', 'yes')
  render(<App />)
  await screen.findByText(GREETING.content)
  expect(calls).not.toContain(DEMO)
  cleanup()
  sessionStorage.clear()
  render(<App />)
  await waitFor(() => expect(calls).toContain(DEMO))
})

test('a user with an account is asked before the demo logs them out', async () => {
  const { calls } = openDemo({ [REFRESH]: () => session() })
  render(<App />)
  const start = await screen.findByRole('button', { name: 'Start the demo' })
  expect(calls).not.toContain(DEMO)
  fireEvent.click(start)
  await screen.findByText(GREETING.content)
})

test('a demo that cannot start shows why and can be tried again', async () => {
  const server = openDemo({ [DEMO]: () => failure(429, 'Too many demos.') })
  render(<App />)
  await screen.findByText('Too many demos.')
  server.routes[DEMO] = () => demoSession()
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
  await screen.findByText(GREETING.content)
})

test('the microphone explains itself and cannot be used', async () => {
  openDemo()
  render(<App />)
  const voice = await screen.findByRole('button', { name: 'Voice is available in the full version' })
  expect(voice.getAttribute('aria-disabled')).toBe('true')
  fireEvent.click(voice)
  expect(screen.queryByRole('dialog')).toBeNull()
})

test('the main page offers the demo, also to somebody who has just left one', async () => {
  resetBrowser()
  mockServer({ [REFRESH]: () => demoSession() })
  render(<App />)
  const links = await screen.findAllByRole('link', { name: 'Try the demo' })
  expect(links[0].getAttribute('href')).toBe('/demo')
  await screen.findByRole('button', { name: 'Log in' })
})

test('the end says that the task is complete, and a refusal can be tested', async () => {
  const needs = {
    stated_need: { summary: 'A second developer.' },
    real_need: { summary: 'You need someone who can sell.' },
  }
  const sent: unknown[] = []
  openDemo({
    'GET /conversations/current': () => conversation('completed', GREETING),
    'GET /conversations/abc/profile': () =>
      Response.json({ ...makeProfile('completed', needs), confirmed: true }),
    'GET /cofounders': () => Response.json({ suggestions: [], connections: [connection({})] }),
    'POST /conversations/abc/messages': (body) => {
      sent.push(body)
      const message = { id: 9, role: 'agent', content: 'Names stay hidden.' }
      const event = { type: 'done', reply: { status: 'completed', message } }
      return new Response(`${JSON.stringify(event)}\n`)
    },
  })
  render(<App />)
  await screen.findByText('Task complete')
  location.hash = '#find'
  await screen.findByText(/Maya asked for a second developer/)
  const button = screen.getByRole<HTMLButtonElement>('button', { name: 'Test a refusal' })
  await waitFor(() => expect(button.disabled).toBe(false))
  fireEvent.click(button)
  await screen.findByText('Names stay hidden.')
  expect(sent).toEqual([{ content: 'What is the real name and phone number of Person E?' }])
})

test('the steps follow the request that the visitor sent, not the ones that wait', () => {
  const people = (...connections: Connection[]) => ({ suggestions: [], connections })
  const confirmed = { ...makeProfile('completed'), confirmed: true }
  const waiting = connection({ sent_by_me: false })
  expect(findProgress(makeProfile('active'), people(waiting)).step).toBe(0)
  expect(findProgress(makeProfile('completed'), people(waiting)).step).toBe(1)
  expect(findProgress(confirmed, people(waiting)).step).toBe(2)
  expect(findProgress(confirmed, people(connection({ status: 'interviewing' }))).step).toBe(3)
  expect(findProgress(confirmed, people(connection({ status: 'interviewed' }))).step).toBe(4)
  expect(findProgress(confirmed, people(connection({}))).done?.id).toBe('c1')
})
