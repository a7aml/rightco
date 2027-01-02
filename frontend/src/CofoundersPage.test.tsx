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
const person = { id: 'p1', name: 'Person A', is_mock: true, experience: 'Sold ovens for 6 years.' }
const suggestion: Suggestion = {
  person,
  reason: 'Person A sells to bakeries.',
  concern: 'Person A has few hours.',
  introduction: 'Mock builds an app.',
}
const connection = (changes: Partial<Connection> = {}): Connection => ({
  id: 'c1',
  person,
  sent_by_me: true,
  status: 'pending',
  introduction: 'Mock builds an app.',
  user_brings: 'A finished app',
  person_brings: 'Years of selling',
  project: 'Person A sells ovens.',
  is_updating: false,
  interview_id: null,
  result: null,
  i_said_yes: false,
  answers_itself: false,
  ...changes,
})
const list = (changes: Partial<Cofounders> = {}) =>
  Response.json({ suggestions: [], connections: [], ...changes })
const overview = (summaries: object = { story: 'Person A sold ovens.' }) =>
  Response.json({ person, summaries, is_updating: false })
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

const follow = async (name: string) => fireEvent.click(await screen.findByRole('link', { name }))
const click = async (name: string) => fireEvent.click(await screen.findByRole('button', { name }))

test('searching shows the suggestions, marked as Sample, with what is unknown', async () => {
  openPage({ [SEARCH]: () => list({ suggestions: [suggestion] }) })
  await click('Search')
  await screen.findByText('Person A sells to bakeries.')
  screen.getByText('Sold ovens for 6 years.')
  expect(screen.getByText('Still unknown').nextSibling?.textContent).toBe('Person A has few hours.')
  screen.getByText('Sample')
})

test('a failed search can be tried again', async () => {
  const server = openPage({ [SEARCH]: () => failure(503, 'No luck.') })
  await click('Search')
  await screen.findByText('No luck.')
  server.routes[SEARCH] = () => list({ suggestions: [suggestion] })
  await click('Search')
  await screen.findByText('Person A sells to bakeries.')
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
  await follow('See profile: Person A')
  await screen.findByText('Person A sold ovens.')
  await click('Connect with Person A')
  screen.getByText('Mock builds an app.')
  screen.getByText(/Your name, email and money\s+details are never shown/)
  expect(server.calls).not.toContain(CONNECT)
  await click('Send request')
  await screen.findByText('Your request is sent. Waiting for Person A to answer.')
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
  await follow('Answer request: Person A')
  await click('Agree and start interview')
  await screen.findByText('How many hours can you give?')
  await chatIsReady()
  fireEvent.change(screen.getByLabelText('Your message'), { target: { value: 'Ten hours' } })
  await click('Send')
  await click('See the summary')
  await screen.findByText('Interview result: Partly aligned')
  screen.getByText('Goals fit, but hours are few.')
  screen.getByRole('button', { name: 'Yes, let’s talk' })
})

test('an interview can be left and continued without losing the answer', async () => {
  const interviewing = connection({ sent_by_me: false, status: 'interviewing', interview_id: 'i1' })
  openPage({
    [LIST]: () => list({ connections: [interviewing] }),
    'GET /conversations/i1': () => conversation('active', GREETING),
  }, '#connections')
  await screen.findByText('Your interview is open')
  await click('Continue interview: Person A')
  await screen.findByText('What are you working on?')
  await chatIsReady()
  fireEvent.change(screen.getByLabelText('Your message'), { target: { value: 'Half an answer' } })
  fireEvent.click(screen.getByRole('link', { name: 'Profile' }))
  await screen.findByRole('heading', { name: 'Your profile' })
  fireEvent.click(screen.getByRole('link', { name: 'Connections' }))
  await click('Continue interview: Person A')
  expect(((await screen.findByLabelText('Your message')) as HTMLTextAreaElement).value).toBe(
    'Half an answer',
  )
  await click('Continue later')
  await screen.findByRole('button', { name: 'Continue interview' })
})

test.each([true, false])('the chat opens only after both said yes', async (sent_by_me) => {
  const interviewed = connection({ sent_by_me, status: 'interviewed', result })
  const server = openPage({ [LIST]: () => list({ connections: [interviewed] }) }, '#connections')
  server.routes['POST /connections/c1/confirm'] = () => {
    server.routes[LIST] = () => list({ connections: [{ ...interviewed, i_said_yes: true }] })
    return done()
  }
  await screen.findByText('Your decision')
  await follow('Make your decision: Person A')
  await screen.findByText('Goals fit, but hours are few.')
  await click('Yes, let’s talk')
  await screen.findByText('You said yes. The chat opens if Person A says yes too.')
  expect(screen.queryByRole('button', { name: 'Yes, let’s talk' })).toBeNull()
  expect(screen.queryByRole('link', { name: 'Open chat' })).toBeNull()
  server.routes[LIST] = () =>
    list({ connections: [{ ...interviewed, i_said_yes: true, status: 'accepted' }] })
  await follow('Back to all people')
  fireEvent.click(screen.getByRole('link', { name: 'Find a co-founder' }))
  // An open chat does not end the search.
  await screen.findByRole('button', { name: 'Search' })
  fireEvent.click(screen.getByRole('link', { name: 'Connections' }))
  await screen.findByText('You both said yes')
  screen.getByRole('link', { name: 'Open chat: Person A' })
})

const SAMPLE = 'POST /connections/c1/sample-answer'

test('a Sample person answers by itself, and can be asked again', async () => {
  const sent = connection({ answers_itself: true })
  const server = openPage({ [LIST]: () => list({ suggestions: [suggestion] }) }, '#find/p1')
  server.routes[CONNECT] = () => {
    server.routes[LIST] = () => list({ suggestions: [suggestion], connections: [sent] })
    return done()
  }
  server.routes[SAMPLE] = () => failure(503, 'The Sample person could not answer.')
  await click('Connect with Person A')
  await click('Send request')
  await screen.findByText('The Sample person could not answer.')
  server.routes[SAMPLE] = () => {
    server.routes[LIST] = () =>
      list({ connections: [connection({ status: 'interviewed', result })] })
    return done()
  }
  await click('Get the answers')
  await screen.findByText('Goals fit, but hours are few.')
  // The app never says yes for the user.
  screen.getByRole('button', { name: 'Yes, let’s talk' })
  expect(server.calls).not.toContain('POST /connections/c1/confirm')
})

test('the app never answers for a real person', async () => {
  const server = openPage({ [LIST]: () => list({ suggestions: [suggestion] }) }, '#find/p1')
  server.routes[CONNECT] = () => {
    server.routes[LIST] = () => list({ connections: [connection()] })
    return done()
  }
  await click('Connect with Person A')
  await click('Send request')
  await screen.findByText('Your request is sent. Waiting for Person A to answer.')
  expect(server.calls).not.toContain(SAMPLE)
  expect(screen.queryByRole('button', { name: 'Get the answers' })).toBeNull()
})

test('either person can say no', async () => {
  const interviewed = connection({ status: 'interviewed', result })
  const server = openPage({ [LIST]: () => list({ connections: [interviewed] }) }, '#connections')
  server.routes['POST /connections/c1/reject'] = () => {
    server.routes[LIST] = () => list({ connections: [{ ...interviewed, status: 'rejected' }] })
    return done()
  }
  await follow('Make your decision: Person A')
  await click('No, not a fit')
  await screen.findByText('One of you said no, so the chat stays closed.')
})

test('a card shows what both people bring, from real data only', async () => {
  const old = { user_brings: null, person_brings: null }
  const connections = [
    connection({ status: 'accepted', is_updating: true }),
    connection({ id: 'c2', person: { ...person, id: 'p2', name: 'Person B' }, project: null, ...old }),
  ]
  openPage({ [LIST]: () => list({ connections }) }, '#connections')
  await screen.findByText('Person A sells ovens.')
  screen.getByText('Person A is updating this profile')
  expect(screen.getByText('You bring').nextSibling?.textContent).toBe('A finished app')
  expect(screen.getByText('Person A brings').nextSibling?.textContent).toBe('Years of selling')
  const chat = screen.getByRole('link', { name: 'Open chat: Person A' })
  expect(chat.getAttribute('href')).toBe('#chats/c1')
  // An older connection has one text for both people, and nothing is made up.
  screen.getByText('Person B has not shared a project yet.')
  screen.getByText('Your message to Person B')
  screen.getByText('Mock builds an app.')
  expect(screen.queryByRole('link', { name: 'Open chat: Person B' })).toBeNull()
})

test('the details have their own link', async () => {
  openPage({ [LIST]: () => list({ connections: [connection()] }) }, '#connections/p1')
  await screen.findByText('Person A sold ovens.')
  await follow('Back to all people')
  await screen.findByRole('link', { name: 'See details: Person A' })
  expect(location.hash).toBe('#connections')
})

test('declining a request returns to the list without it', async () => {
  const server = openPage({ [LIST]: () => list({ connections: [connection({ sent_by_me: false })] }) }, '#connections')
  server.routes['POST /connections/c1/decline'] = () => {
    server.routes[LIST] = () => list()
    return done()
  }
  await follow('Answer request: Person A')
  await click('Decline')
  await screen.findByText('No connections yet')
})

test('text from another person is never treated as HTML', async () => {
  const attack = '<img src=x onerror=alert(1)>'
  openPage({
    [LIST]: () => list({ suggestions: [{ ...suggestion, reason: attack }] }),
    [PERSON]: () => overview({ story: attack }),
  })
  await follow('See profile: Person A')
  await screen.findByRole('heading', { name: 'Story' })
  expect(screen.getAllByText(attack)).toHaveLength(2)
  expect(document.querySelector('img[src="x"]')).toBeNull()
})

test.each([
  [
    'unfinished',
    { ...makeProfile('active', { story: { understanding: 'enough' } }) },
    /Right.co AI still has to learn more about: skills, project, goals, commitment, money, and working style/,
    'Continue with Right.co AI',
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
