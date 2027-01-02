import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'
import type { Connection } from './api/cofounders'
import { GREETING, conversation, failure, mockServer, resetBrowser, session } from './testServer'

const connection: Connection = {
  id: 'c1',
  person: { id: 'p1', name: 'Person A', is_mock: true, experience: null },
  sent_by_me: true,
  status: 'accepted',
  introduction: 'Hello.',
  user_brings: null,
  person_brings: null,
  project: 'Person A sells ovens.',
  is_updating: false,
  interview_id: null,
  result: null,
  i_said_yes: false,
  answers_itself: false,
}
const created_at = new Date().toISOString()
const report = {
  id: 7,
  category: 'person',
  details: '<img src=x onerror=alert(1)>',
  person_name: 'Person A',
  status: 'received',
  answer: '',
  created_at,
}
const done = () => new Response(null, { status: 204 })
const people = (...connections: Connection[]) => Response.json({ suggestions: [], connections })

afterEach(cleanup)

function openPage(hash: string, routes: Parameters<typeof mockServer>[0] = {}) {
  resetBrowser({ hash })
  const server = mockServer({
    'GET /conversations/current': () => conversation('completed', GREETING),
    'GET /cofounders': () => people(connection),
    'GET /cofounders/p1': () =>
      Response.json({ person: connection.person, summaries: {}, is_updating: false }),
    ...routes,
  })
  render(<App />)
  return server
}

const click = async (name: string) => fireEvent.click(await screen.findByRole('button', { name }))
const type = async (label: string, value: string) =>
  fireEvent.change(await screen.findByLabelText(label), { target: { value } })

test('a report is sent only by a click, and messages only when chosen', async () => {
  const bodies: unknown[] = []
  const { calls } = openPage('#help/p1', {
    'POST /reports': (body) => (bodies.push(body), done()),
    'GET /reports': () => Response.json(bodies.length ? [report] : []),
  })
  await type('What happened?', ' Not kind ')
  const box = screen.getByRole<HTMLInputElement>('checkbox')
  expect(box.checked).toBe(false)
  expect(calls).not.toContain('POST /reports')
  await click('Send')
  await screen.findByText('Your report is sent. The answer will appear below.')
  expect(bodies).toEqual([
    { category: 'person', details: 'Not kind', person_id: 'p1', include_messages: false },
  ])
  // Text from a report is never treated as HTML.
  await screen.findByText(report.details)
  expect(document.querySelector('img')).toBeNull()
})

test('a report that fails keeps the text', async () => {
  openPage('#help', { 'POST /reports': () => failure(429, 'Too many.') })
  await type('What is it about?', 'ai')
  await type('What happened?', 'Something odd')
  await click('Send')
  await screen.findByText('Too many.')
  expect(screen.getByLabelText<HTMLTextAreaElement>('What happened?').value).toBe('Something odd')
})

test('only a reviewer has the Reports page in the menu, and can answer', async () => {
  const bodies: unknown[] = []
  openPage('#reports', {
    'POST /auth/refresh': () => session('token', 'mock-user', false, true),
    'GET /admin/reports': () =>
      Response.json({
        reports: [{ ...report, reporter_name: 'Omar Mock', messages: [] }],
        has_more: false,
      }),
    'PATCH /admin/reports/7': (body) => (bodies.push(body), done()),
  })
  await screen.findByRole('link', { name: 'Reports' })
  await type('Answer to Omar Mock', 'We are looking at it.')
  await type('Status', 'solved')
  await click('Save')
  await screen.findByText('No open reports.')
  expect(bodies).toEqual([{ status: 'solved', answer: 'We are looking at it.' }])
  cleanup()
  openPage('#chat')
  await screen.findByText(GREETING.content)
  expect(screen.queryByRole('link', { name: 'Reports' })).toBeNull()
})

test('ending a connection asks first and then closes it', async () => {
  let ended = false
  const { calls } = openPage('#connections/p1', {
    'GET /cofounders': () => people(ended ? { ...connection, status: 'ended', project: null } : connection),
    'POST /connections/c1/end': () => ((ended = true), done()),
  })
  await click('End connection')
  expect(calls).not.toContain('POST /connections/c1/end')
  await click('End connection')
  await screen.findByText('Connection ended')
  screen.getByRole('link', { name: 'Report a problem: Person A' })
  expect(screen.queryByRole('link', { name: 'Open chat: Person A' })).toBeNull()
})

test('the fixed text and the way to a person come from the app, not the AI', async () => {
  const reply = { id: 2, role: 'agent' as const, content: 'I am sorry.', handover: 'distress' as const }
  const { calls } = openPage('#chat', {
    'GET /conversations/current': () => conversation('active', GREETING, reply),
  })
  const note = await screen.findByRole('note')
  within(note).getByText(/call your local emergency number/)
  expect(within(note).getByRole('link', { name: 'Get help' }).getAttribute('href')).toBe('#help')
  expect(calls).not.toContain('POST /reports')
})

test('deleting an account needs the password, and a wrong one keeps the account', async () => {
  const bodies: unknown[] = []
  const server = openPage('#profile', {
    'POST /account/delete': (body) => (bodies.push(body), failure(403, 'The password is wrong.')),
  })
  await click('Delete my account')
  await type('Password', 'wrong')
  await click('Delete my account')
  await screen.findByText('The password is wrong.')
  server.routes['POST /account/delete'] = done
  await click('Delete my account')
  await screen.findByRole('heading', { name: /co-founder/i, level: 1 })
  expect(bodies).toEqual([{ password: 'wrong' }])
})

test('the download is a file', async () => {
  const save = vi.fn(() => 'blob:mock')
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: save, revokeObjectURL: () => {} }))
  openPage('#profile', { 'GET /account/export': () => Response.json({ account: {} }) })
  await click('Download my data')
  await waitFor(() => expect(save).toHaveBeenCalledOnce())
})

test('everyone can read the privacy page', async () => {
  resetBrowser({ hash: '#privacy' })
  mockServer({ 'POST /auth/refresh': () => failure(401, 'Please log in again.') })
  render(<App />)
  await screen.findByRole('heading', { name: 'How Right.co uses your data' })
  screen.getByRole('heading', { name: 'What goes to OpenAI' })
})
