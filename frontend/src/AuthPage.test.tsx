import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'
import { GREETING, chatIsReady, conversation, failure, mockServer, resetBrowser, session } from './testServer'

const CURRENT = 'GET /conversations/current'
const REFRESH = 'POST /auth/refresh'
const SEND = 'POST /conversations/abc/messages'
const loggedOut = () => failure(401, 'Please log in again.')
const chat = () => conversation('active', GREETING)

afterEach(cleanup)

const button = (name: string) => screen.getByRole('button', { name })
const click = async (name: string) =>
  fireEvent.click((await screen.findAllByRole('button', { name }))[0])
const field = (name: string) => screen.getByLabelText(name) as HTMLInputElement
const type = (name: string, value: string) =>
  fireEvent.change(field(name), { target: { value } })

/** Follows the form's own rules, as a real click on the button would. */
const submit = (name: string) => fireEvent.submit(button(name).closest('form')!)

test('a visitor signs up and lands in the conversation', async () => {
  resetBrowser()
  const bodies: unknown[] = []
  const { calls } = mockServer({
    [REFRESH]: loggedOut,
    'POST /auth/signup': (body) => (bodies.push(body), session()),
    [CURRENT]: () => Response.json(null),
    'POST /conversations': chat,
  })
  render(<App />)
  await screen.findByRole('button', { name: 'Log in' })
  expect(calls).toEqual([REFRESH])
  await click('Create an account')
  type('Name', 'Mock Person')
  type('Email', ' mock@example.com ')
  type('Password', 'mock horse battery staple')
  const privacy = screen.getByRole('checkbox') as HTMLInputElement
  expect(privacy.required).toBe(true)
  fireEvent.click(privacy)
  submit('Create account')
  await screen.findByText(GREETING.content)
  expect(bodies).toEqual([
    {
      name: 'Mock Person',
      email: 'mock@example.com',
      password: 'mock horse battery staple',
      accepts_privacy: true,
    },
  ])
  expect(localStorage).toHaveLength(0)
  expect(sessionStorage).toHaveLength(0)
})

test('a wrong login shows the error, keeps the form and does not refresh', async () => {
  resetBrowser({ hash: '#login' })
  const { calls } = mockServer({
    [REFRESH]: loggedOut,
    'POST /auth/login': () => failure(401, 'The email or password is wrong.'),
  })
  render(<App />)
  await screen.findByRole('heading', { name: 'Log in' })
  type('Email', 'mock@example.com')
  submit('Log in')
  expect((await screen.findByRole('alert')).textContent).toBe('The email or password is wrong.')
  expect(field('Email').value).toBe('mock@example.com')
  expect(calls).toEqual([REFRESH, 'POST /auth/login'])
})

test('the forms work with password managers, and the password can be shown', async () => {
  resetBrowser({ hash: '#signup' })
  mockServer({ [REFRESH]: loggedOut })
  render(<App />)
  await screen.findByRole('heading', { name: 'Create your account' })
  expect(field('Email').autocomplete).toBe('username')
  expect(field('Password').autocomplete).toBe('new-password')
  expect(field('Password').type).toBe('password')
  await click('Show password')
  expect(field('Password').type).toBe('text')
  await click('Log in')
  expect(field('Password').autocomplete).toBe('current-password')
})

test('a private page asks a visitor to log in', async () => {
  resetBrowser({ hash: '#profile' })
  const { calls } = mockServer({ [REFRESH]: loggedOut })
  render(<App />)
  await screen.findByRole('heading', { name: 'Log in' })
  expect(calls).toEqual([REFRESH])
})

test('a failed restore is not treated as logged out', async () => {
  resetBrowser({ hash: '#chat' })
  const server = mockServer({ [REFRESH]: () => failure(429, 'Too many attempts.'), [CURRENT]: chat })
  render(<App />)
  await screen.findByText('Too many attempts.')
  server.routes[REFRESH] = () => session()
  await click('Try again')
  await screen.findByText(GREETING.content)
})

test('logging out returns to the public page, and a failure says so', async () => {
  resetBrowser({ hash: '#chat' })
  const server = mockServer({ [CURRENT]: chat, 'POST /auth/logout': () => failure(500, 'Not yet.') })
  render(<App />)
  await click('Log out')
  await screen.findByText('Not yet.')
  screen.getByText(GREETING.content)
  server.routes['POST /auth/logout'] = () => new Response(null, { status: 204 })
  await click('Log out')
  await screen.findByRole('heading', { name: 'Log in' })
  expect(screen.queryByText(GREETING.content)).toBeNull()
})

test('an unsent message survives when the login ends, but only for the same user', async () => {
  resetBrowser({ hash: '#chat' })
  const server = mockServer({
    [CURRENT]: chat,
    'GET /conversations/abc': loggedOut,
    [SEND]: loggedOut,
    'POST /auth/login': () => session('new', 'someone-else'),
    'POST /auth/logout': () => new Response(null, { status: 204 }),
  })
  render(<App />)
  await screen.findByText(GREETING.content)
  server.routes[REFRESH] = loggedOut
  await chatIsReady()
  type('Your message', 'A long answer')
  await click('Send')
  await screen.findByRole('heading', { name: 'Log in' })

  submit('Log in')
  await screen.findByText(GREETING.content)
  expect(field('Your message').value).toBe('')
  await click('Log out')
  await screen.findByRole('heading', { name: 'Log in' })

  server.routes['POST /auth/login'] = () => session('newer')
  submit('Log in')
  await waitFor(() => expect(field('Your message').value).toBe('A long answer'))
})
