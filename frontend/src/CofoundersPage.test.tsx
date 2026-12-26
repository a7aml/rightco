import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'
import type { Cofounders, Connection, Suggestion } from './api/cofounders'
import { GREETING, conversation, failure, mockServer, resetBrowser } from './testServer'

const LIST = 'GET /cofounders'
const SEARCH = 'POST /cofounders/search'
const CONNECT = 'POST /connections'
const PERSON = 'GET /cofounders/p1'
const person = { id: 'p1', name: 'Sara Mock', is_mock: true }
const suggestion: Suggestion = {
  person,
  reason: 'She sells to bakeries.',
  concern: 'She has few hours.',
  introduction: 'Hello from the agent.',
}
const connection = (changes: Partial<Connection> = {}): Connection => ({
  id: 'c1',
  person,
  sent_by_me: true,
  status: 'pending',
  introduction: 'Hello from the agent.',
  ...changes,
})
const list = (changes: Partial<Cofounders> = {}) =>
  Response.json({ suggestions: [], connections: [], ...changes })
const overview = (summaries: object = { story: 'You sold ovens.' }) =>
  Response.json({ person, summaries })
const done = () => new Response(null, { status: 204 })

beforeEach(() => vi.stubGlobal('scrollTo', () => {}))
afterEach(cleanup)

function openPage(routes: Parameters<typeof mockServer>[0] = {}) {
  resetBrowser({ hash: '#cofounders' })
  const server = mockServer({
    'GET /conversations/current': () => conversation('completed', GREETING),
    [LIST]: () => list(),
    [PERSON]: () => overview(),
    ...routes,
  })
  render(<App />)
  return server
}

const click = async (name: string) => fireEvent.click(await screen.findByRole('button', { name }))

test('searching shows the suggestions, marked as mock', async () => {
  openPage({ [SEARCH]: () => list({ suggestions: [suggestion] }) })
  await click('Search')
  await screen.findByText('She sells to bakeries.')
  screen.getByText('To talk about: She has few hours.')
  screen.getByText('Mock')
})

test('a failed search can be tried again', async () => {
  const server = openPage({ [SEARCH]: () => failure(503, 'No luck.') })
  await click('Search')
  await screen.findByText('No luck.')
  server.routes[SEARCH] = () => list({ suggestions: [suggestion] })
  await click('Search')
  await screen.findByText('She sells to bakeries.')
  expect(screen.queryByText('No luck.')).toBeNull()
})

test('nothing is sent before the user has seen what is shared', async () => {
  const bodies: unknown[] = []
  const server = openPage({ [LIST]: () => list({ suggestions: [suggestion] }) })
  server.routes[CONNECT] = (body) => {
    bodies.push(body)
    server.routes[LIST] = () => list({ suggestions: [suggestion], connections: [connection()] })
    return done()
  }
  await click("See Sara Mock's profile")
  await screen.findByText('You sold ovens.')
  await click('Connect')
  screen.getByText('Hello from the agent.')
  screen.getByText(/Your money details stay hidden/)
  expect(server.calls).not.toContain(CONNECT)
  await click('Send request')
  await screen.findByText('Your request is sent. Waiting for Sara Mock to answer.')
  expect(bodies).toEqual([{ person_id: 'p1' }])
})

test('accepting a request makes them co-founders and loads the full profile', async () => {
  const received = connection({ sent_by_me: false })
  const server = openPage({ [LIST]: () => list({ connections: [received] }) })
  server.routes['POST /connections/c1/accept'] = () => {
    server.routes[LIST] = () => list({ connections: [{ ...received, status: 'accepted' }] })
    server.routes[PERSON] = () => overview({ money_and_equity: 'You have savings.' })
    return done()
  }
  await screen.findByText('Wants to connect with you')
  await click('Open Sara Mock')
  await click('Accept')
  await screen.findByText('You have savings.')
  await click('Back to all people')
  await screen.findByText('You and Sara Mock are co-founders.')
  expect(screen.queryByRole('button', { name: 'Search' })).toBeNull()
})

test('declining a request returns to the list without it', async () => {
  const server = openPage({ [LIST]: () => list({ connections: [connection({ sent_by_me: false })] }) })
  server.routes['POST /connections/c1/decline'] = () => {
    server.routes[LIST] = () => list()
    return done()
  }
  await click('Open Sara Mock')
  await click('Decline')
  await waitFor(() => expect(screen.queryByText('Your connections')).toBeNull())
  screen.getByText('Find the right person')
})

test('text from another person is never treated as HTML', async () => {
  const attack = '<img src=x onerror=alert(1)>'
  openPage({
    [LIST]: () => list({ suggestions: [{ ...suggestion, reason: attack }] }),
    [PERSON]: () => overview({ story: attack }),
  })
  await click("See Sara Mock's profile")
  expect(await screen.findAllByText(attack)).toHaveLength(2)
  expect(document.querySelector('img[src="x"]')).toBeNull()
})
