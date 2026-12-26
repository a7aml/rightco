import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'
import { GREETING, conversation, makeProfile, mockServer, resetBrowser } from './testServer'

const PROFILE = 'GET /conversations/abc/profile'
const EDIT = 'PATCH /conversations/abc/profile/story'
const CONFIRM = 'POST /conversations/abc/profile/confirm'
const done = () => new Response(null, { status: 204 })
const failed = () => Response.json({ error: 'Not saved.' }, { status: 500 })

const finished = () =>
  Response.json(
    makeProfile('completed', {
      stated_need: { understanding: 'enough', summary: 'A developer.' },
      real_need: { understanding: 'enough', summary: 'Someone who sells.' },
      story: { understanding: 'enough', summary: 'You bake.' },
    }),
  )

afterEach(cleanup)

function openProfile(routes: Parameters<typeof mockServer>[0] = {}, hash = '#profile') {
  resetBrowser({ hash })
  const server = mockServer({
    'GET /conversations/current': () => conversation('completed', GREETING),
    [PROFILE]: finished,
    ...routes,
  })
  render(<App />)
  return server
}

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const click = (name: string) => fireEvent.click(button(name))

test('shows the stated need, then the real need, then the topics', async () => {
  openProfile()
  await screen.findByText('Someone who sells.')
  const titles = screen.getAllByRole('heading', { level: 2 }).map((title) => title.textContent)
  expect(titles.slice(0, 3)).toEqual([
    'What you said you need',
    'What you really need',
    'Your story',
  ])
  expect(titles).toHaveLength(9)
  expect(screen.getByRole('main').className).toBe('')
})

test('the reveal plays only when coming from the chat', async () => {
  openProfile({}, '#chat')
  fireEvent.click(await screen.findByRole('button', { name: 'See your profile' }))
  await screen.findByText('Someone who sells.')
  expect(screen.getByRole('main').className).toBe('reveal')
})

test('a failed edit keeps the text and can be tried again', async () => {
  const bodies: unknown[] = []
  const server = openProfile({ [EDIT]: failed })
  await screen.findByText('You bake.')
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
    return done()
  }
  click('Try again')
  await waitFor(() => expect(document.activeElement).toBe(button('Edit Your story')))
  expect(screen.getByText('You bake bread.').tagName).toBe('P')
  expect(bodies).toEqual([{ summary: 'You bake bread.' }])
  expect(button('Confirm my profile').disabled).toBe(false)
})

test('confirms, and an edit afterwards asks for confirmation again', async () => {
  openProfile({ [CONFIRM]: done, [EDIT]: done })
  await screen.findByText('You bake.')
  click('Confirm my profile')
  await screen.findByText('Your profile is confirmed. You can now find a co-founder and see your requests.')
  click('Edit Your story')
  fireEvent.change(screen.getByLabelText('Your story'), { target: { value: 'New' } })
  click('Save')
  await waitFor(() => button('Confirm my profile'))
})

test('a profile that does not load can be tried again', async () => {
  const server = openProfile({ [PROFILE]: failed })
  await screen.findByText('Not saved.')
  server.routes[PROFILE] = finished
  click('Try again')
  await screen.findByText('Someone who sells.')
})

test('a copy from before the end is never shown as the profile', async () => {
  openProfile({ [PROFILE]: () => Response.json(makeProfile('active')) })
  await screen.findByText('Loading your profile')
  expect(screen.queryByText('What you really need')).toBeNull()
})
