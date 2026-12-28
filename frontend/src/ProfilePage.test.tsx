import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'
import { GREETING, conversation, makeProfile, mockServer, resetBrowser } from './testServer'

const PROFILE = 'GET /conversations/abc/profile'
const EDIT = 'PATCH /conversations/abc/profile/story'
const CONFIRM = 'POST /conversations/abc/profile/confirm'
const done = () => new Response(null, { status: 204 })
const failed = () => Response.json({ error: 'Not saved.' }, { status: 500 })

const finished = (story = 'You bake.') => () =>
  Response.json(
    makeProfile('completed', {
      stated_need: { understanding: 'enough', summary: 'A developer.' },
      real_need: { understanding: 'enough', summary: 'Someone who sells.' },
      story: { understanding: 'enough', summary: story },
    }),
  )

afterEach(cleanup)

function openProfile(routes: Parameters<typeof mockServer>[0] = {}, hash = '#profile') {
  resetBrowser({ hash })
  const server = mockServer({
    'GET /conversations/current': () => conversation('completed', GREETING),
    [PROFILE]: finished(),
    ...routes,
  })
  render(<App />)
  return server
}

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = (name: string) => fireEvent.click(button(name))

test('shows who the user is, the real need and every topic', async () => {
  openProfile()
  await screen.findByText('Someone who sells.')
  const titles = screen.getAllByRole('heading', { level: 2 }).map((title) => title.textContent)
  expect(titles).toEqual([
    'Mock Person',
    'What you really need',
    'What you said you need',
    'Your story',
    'Skills',
    'Project',
    'Goals',
    'Commitment',
    'Working style',
    'Money',
    'Your data',
  ])
  screen.getByText('3 of 9 parts filled in')
  const update = screen.getByRole('link', { name: 'Update with Rightco AI' })
  expect(update.getAttribute('href')).toBe('#chat')
  expect(document.querySelectorAll('mark')).toHaveLength(1)
  expect(screen.getByRole('main').className).not.toContain('reveal')
})

test('the user can read what others see', async () => {
  const shared = { summaries: { story: 'Mock bakes.' }, money_summary: 'Mock has savings.' }
  openProfile({
    [PROFILE]: () => Response.json({ ...makeProfile('completed'), confirmed: true }),
    'GET /shared-profile': () => Response.json(shared),
  })
  fireEvent.click(await screen.findByRole('button', { name: 'See what others see' }))
  await screen.findByText('Mock bakes.')
  screen.getByText('only your co-founder')
})

test('the reveal plays only when coming from the chat', async () => {
  openProfile({}, '#chat')
  fireEvent.click(await screen.findByRole('button', { name: 'See your profile' }))
  await screen.findByText('Someone who sells.')
  expect(screen.getByRole('main').className).toContain('reveal')
})

test('a failed edit keeps the text and can be tried again', async () => {
  const bodies: unknown[] = []
  const server = openProfile({ [EDIT]: failed })
  await screen.findAllByText('You bake.')
  click('Edit Your story')
  const field = screen.getByLabelText('Your story') as HTMLTextAreaElement
  expect(document.activeElement).toBe(field)
  expect(button('Confirm my profile').disabled).toBe(true)
  fireEvent.change(field, { target: { value: ' You bake bread. ' } })
  click('Save')
  await screen.findByText('Not saved.')
  expect(field.value).toBe(' You bake bread. ')

  server.routes[EDIT] = (body) => {
    bodies.push(body)
    server.routes[PROFILE] = finished('You bake bread.')
    return done()
  }
  click('Try again')
  await waitFor(() => expect(document.activeElement).toBe(button('Edit Your story')))
  expect(screen.getAllByText('You bake bread.')).toHaveLength(2)
  expect(document.querySelector('.just-saved')?.textContent).toContain('You bake bread.')
  expect(screen.getByText('Saved')).toBeTruthy()
  expect(bodies).toEqual([{ summary: 'You bake bread.' }])
  expect(button('Confirm my profile').disabled).toBe(false)
})

test('confirms, and an edit afterwards asks for confirmation again', async () => {
  openProfile({ [CONFIRM]: done, [EDIT]: done })
  await screen.findAllByText('You bake.')
  click('Confirm my profile')
  await screen.findByText('Your profile is confirmed. You can now find a co-founder.')
  click('Edit Your story')
  fireEvent.change(screen.getByLabelText('Your story'), { target: { value: 'New' } })
  click('Save')
  await waitFor(() => button('Confirm my profile'))
})

test('a profile that does not load can be tried again', async () => {
  const server = openProfile({ [PROFILE]: failed })
  await screen.findByText('Not saved.')
  server.routes[PROFILE] = finished()
  click('Try again')
  await screen.findByText('Someone who sells.')
})

test('a copy from before the end is never shown as the profile', async () => {
  openProfile({ [PROFILE]: () => Response.json(makeProfile('active')) })
  await screen.findByText('Loading your profile')
  expect(screen.queryByText('What you really need')).toBeNull()
})

test('an unfinished profile can be filled in, and the real need stays hidden', async () => {
  const story = { understanding: 'partial', summary: 'I bake.' } as const
  const server = openProfile({
    'GET /conversations/current': () => conversation('active', GREETING),
    [PROFILE]: () => Response.json(makeProfile('active')),
    [EDIT]: () => {
      server.routes[PROFILE] = () => Response.json(makeProfile('active', { story }))
      return done()
    },
  })
  await screen.findByText('You will see this when your talk with Rightco AI is finished.')
  expect(screen.queryByRole('button', { name: /What you really need/ })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Confirm my profile' })).toBeNull()
  expect(screen.getByRole('link', { name: 'Continue with Rightco AI' })).toBeTruthy()
  click('Add Your story')
  fireEvent.change(screen.getByLabelText('Your story'), { target: { value: 'I bake.' } })
  click('Save')
  await waitFor(() => button('Edit Your story'))

  // The chat uses the same profile.
  fireEvent.click(screen.getByRole('link', { name: 'Continue with Rightco AI' }))
  await screen.findByRole('complementary')
  expect(screen.getByText('I bake.')).toBeTruthy()
})

test('an edit is kept while the user visits another page', async () => {
  openProfile()
  await screen.findAllByText('You bake.')
  const leave = () => !window.dispatchEvent(new Event('beforeunload', { cancelable: true }))
  click('Edit Your story')
  expect(leave()).toBe(false)
  fireEvent.change(screen.getByLabelText('Your story'), { target: { value: 'Half a thou' } })
  expect(leave()).toBe(true)
  fireEvent.click(screen.getByRole('link', { name: 'Connections' }))
  await screen.findByRole('heading', { name: 'Connections' })
  fireEvent.click(screen.getByRole('link', { name: 'Profile' }))
  const field = (await screen.findByLabelText('Your story')) as HTMLTextAreaElement
  expect(field.value).toBe('Half a thou')
  click('Cancel')
  await screen.findAllByText('You bake.')
  expect(leave()).toBe(false)
})
