import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'
import type { Cofounders, Connection, Suggestion } from './api/cofounders'
import type { Profile } from './api/profile'
import {
  GREETING,
  chatIsReady,
  controlledStream,
  conversation,
  failure,
  makeProfile,
  mockServer,
  resetBrowser,
} from './testServer'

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
  project: 'You sell ovens.',
  interview_id: null,
  result: null,
  ...changes,
})
const list = (changes: Partial<Cofounders> = {}) =>
  Response.json({ suggestions: [], connections: [], ...changes })
const overview = (summaries: object = { story: 'You sold ovens.' }) =>
  Response.json({ person, summaries })
const done = () => new Response(null, { status: 204 })

afterEach(cleanup)

const profileRoute = (profile: Partial<Profile>) => ({
  'GET /conversations/abc/profile': () =>
    Response.json({ ...makeProfile('completed'), confirmed: true, ...profile }),
})

function openPage(routes: Parameters<typeof mockServer>[0] = {}, hash = '#find') {
  resetBrowser({ hash })
  const server = mockServer({
    'GET /conversations/current': () => conversation('completed', GREETING),
    [LIST]: () => list(),
    [PERSON]: () => overview(),
    ...profileRoute({}),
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

const result = { alignment: 'partly' as const, summary: 'Goals fit, but hours are few.' }

test('agreeing opens the interview, and finishing it shows the summary', async () => {
  const received = connection({ sent_by_me: false })
  const interviewing = connection({ sent_by_me: false, status: 'interviewing', interview_id: 'i1' })
  const question = { id: 9, role: 'agent' as const, content: 'How many hours can you give?' }
  const server = openPage({
    [LIST]: () => list({ connections: [received] }),
    'GET /conversations/i1': () =>
      Response.json({ id: 'i1', status: 'active', messages: [question], has_more: false }),
  }, '#connections')
  server.routes['POST /connections/c1/accept'] = () => {
    server.routes[LIST] = () => list({ connections: [interviewing] })
    return done()
  }
  server.routes['POST /conversations/i1/messages'] = () => {
    server.routes[LIST] = () => list({ connections: [{ ...interviewing, status: 'interviewed', result }] })
    const message = { id: 11, role: 'agent', content: 'Thank you.' }
    const stream = controlledStream()
    stream.send({ type: 'done', reply: { status: 'completed', message } })
    return stream.response
  }
  await screen.findByText('Wants to connect with you')
  await click('Open Sara Mock')
  await click('Agree and start interview')
  await screen.findByText('How many hours can you give?')
  await chatIsReady()
  fireEvent.change(screen.getByLabelText('Your message'), { target: { value: 'Ten hours' } })
  await click('Send')
  await click('See the summary')
  await screen.findByText('Interview result: Partly aligned')
  screen.getByText('Goals fit, but hours are few.')
  await screen.findByText('Your interview is done. Waiting for Sara Mock to decide.')
  expect(screen.queryByRole('button', { name: 'Become co-founders' })).toBeNull()
})

test('an interview can be left and continued without losing the answer', async () => {
  const interviewing = connection({ sent_by_me: false, status: 'interviewing', interview_id: 'i1' })
  openPage({
    [LIST]: () => list({ connections: [interviewing] }),
    'GET /conversations/i1': () => conversation('active', GREETING),
  }, '#connections')
  await screen.findByText('Their agent has questions for you')
  await click('Open Sara Mock')
  await click('Continue the interview')
  await screen.findByText('What are you working on?')
  await chatIsReady()
  fireEvent.change(screen.getByLabelText('Your message'), { target: { value: 'Half an answer' } })
  fireEvent.click(screen.getByRole('link', { name: 'Profile' }))
  await screen.findByRole('heading', { name: 'Your profile' })
  fireEvent.click(screen.getByRole('link', { name: 'Connections' }))
  await click('Open Sara Mock')
  await click('Continue the interview')
  expect(((await screen.findByLabelText('Your message')) as HTMLTextAreaElement).value).toBe(
    'Half an answer',
  )
  await click('Continue later')
  await screen.findByRole('button', { name: 'Continue the interview' })
})

test('the sender reads the summary and makes them co-founders', async () => {
  const interviewed = connection({ status: 'interviewed', result })
  const server = openPage({ [LIST]: () => list({ connections: [interviewed] }) }, '#connections')
  server.routes['POST /connections/c1/confirm'] = () => {
    server.routes[LIST] = () => list({ connections: [{ ...interviewed, status: 'accepted' }] })
    server.routes[PERSON] = () => overview({ money_and_equity: 'You have savings.' })
    return done()
  }
  await screen.findByText('The interview is done. Your decision')
  await click('Open Sara Mock')
  await screen.findByText('Goals fit, but hours are few.')
  await click('Become co-founders')
  await screen.findByText('You have savings.')
  await click('Back to all people')
  await screen.findByText('Your co-founder')
  fireEvent.click(screen.getByRole('link', { name: 'Find a co-founder' }))
  await screen.findByText(/You and Sara Mock are co-founders/)
  expect(screen.queryByRole('button', { name: 'Search' })).toBeNull()
})

test('the sender can decide it is not a fit', async () => {
  const interviewed = connection({ status: 'interviewed', result })
  const server = openPage({ [LIST]: () => list({ connections: [interviewed] }) }, '#connections')
  server.routes['POST /connections/c1/reject'] = () => {
    server.routes[LIST] = () => list({ connections: [{ ...interviewed, status: 'rejected' }] })
    return done()
  }
  await click('Open Sara Mock')
  await click('Not a fit')
  await screen.findByText('You decided not to continue.')
})

test('the list says what they do and why they match, from real data only', async () => {
  const connections = [
    connection(),
    connection({ id: 'c2', person: { ...person, id: 'p2', name: 'Omar Mock' }, project: null }),
  ]
  openPage({ [LIST]: () => list({ connections, suggestions: [suggestion] }) }, '#connections')
  await screen.findByText('“You sell ovens.”')
  screen.getByText('Why you match')
  screen.getByText('She sells to bakeries.')
  // Without a match reason or a project, the page says what it does have.
  screen.getByText('Your agent wrote')
  screen.getByText('Hello from the agent.')
  screen.getByText('They are changing their profile right now.')
})

test('declining a request returns to the list without it', async () => {
  const server = openPage({ [LIST]: () => list({ connections: [connection({ sent_by_me: false })] }) }, '#connections')
  server.routes['POST /connections/c1/decline'] = () => {
    server.routes[LIST] = () => list()
    return done()
  }
  await click('Open Sara Mock')
  await click('Decline')
  await screen.findByText(/You have no connections yet/)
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

test.each([
  [
    'unfinished',
    { ...makeProfile('active', { story: { understanding: 'enough' } }) },
    /still has to learn more about: skills, project, goals, commitment, money, and working style/,
    'Continue the chat',
    '#chat',
  ],
  [
    'unconfirmed',
    { confirmed: false },
    /you have not confirmed it yet/,
    'Check your profile',
    '#profile',
  ],
])('an %s profile says what is missing instead of searching', async (_, profile: Partial<Profile>, text, name, href) => {
  const status = profile.status ?? 'completed'
  openPage({
    ...profileRoute(profile),
    'GET /conversations/current': () => conversation(status, GREETING),
  })
  await screen.findByText(text)
  expect(screen.getByRole('link', { name }).getAttribute('href')).toBe(href)
  expect(screen.queryByRole('button', { name: 'Search' })).toBeNull()
})
