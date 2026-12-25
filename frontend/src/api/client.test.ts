import { expect, test } from 'vitest'
import { failure, mockServer, resetBrowser, session } from '../testServer'
import { ApiError, getSession, open, refreshSession, request } from './client'

const REFRESH = 'POST /auth/refresh'
const SEND = 'POST /messages'

/** A backend that only accepts the newest token, and counts the messages it saved. */
async function setUp() {
  resetBrowser()
  const saved: unknown[] = []
  let valid = 'first'
  const server = mockServer({
    [REFRESH]: () => session(valid),
    [SEND]: (body, headers) => {
      if (headers.Authorization !== `Bearer ${valid}`) return failure(401, 'Please log in.')
      saved.push(body)
      return Response.json(saved.length)
    },
  })
  await refreshSession()
  server.calls.length = 0
  return { ...server, saved, expireToken: () => void (valid = 'second') }
}

test('an expired token is refreshed once and the message is saved once', async () => {
  const { calls, saved, expireToken } = await setUp()
  expireToken()
  await request('/messages', 'POST', { content: 'Hi' })
  expect(calls).toEqual([SEND, REFRESH, SEND])
  expect(saved).toEqual([{ content: 'Hi' }])
})

test('requests that expire together share one refresh', async () => {
  const { calls, saved, expireToken } = await setUp()
  expireToken()
  await Promise.all([1, 2, 3].map((n) => request('/messages', 'POST', { n })))
  expect(calls.filter((call) => call === REFRESH)).toHaveLength(1)
  expect(saved).toHaveLength(3)
})

test('it retries only once', async () => {
  const { calls, routes } = await setUp()
  routes[SEND] = () => failure(401, 'Please log in.')
  await expect(request('/messages', 'POST', {})).rejects.toMatchObject({ status: 401 })
  expect(calls).toEqual([SEND, REFRESH, SEND])
})

test('a network failure or server error is never sent again', async () => {
  const { calls, routes } = await setUp()
  routes[SEND] = () => Promise.reject(new TypeError('offline'))
  await expect(open('/messages', 'POST', {})).rejects.toBeInstanceOf(ApiError)
  routes[SEND] = () => failure(503, 'Busy.')
  await expect(open('/messages', 'POST', {})).rejects.toThrow('Busy.')
  expect(calls).toEqual([SEND, SEND])
})

test('only a refused refresh ends the login', async () => {
  const { routes, expireToken } = await setUp()
  expireToken()
  routes[REFRESH] = () => failure(429, 'Wait.')
  await expect(request('/messages', 'POST', {})).rejects.toThrow('Wait.')
  expect(getSession()).not.toBeNull()
  routes[REFRESH] = () => failure(401, 'Please log in again.')
  await expect(request('/messages', 'POST', {})).rejects.toThrow('Please log in again.')
  expect(getSession()).toBeNull()
})

test('every request carries the header other websites cannot send', async () => {
  const { routes } = await setUp()
  let sent: Record<string, string> = {}
  routes[SEND] = (_, headers) => ((sent = headers), Response.json(1))
  await request('/messages', 'POST', {})
  expect(sent['X-Requested-With']).toBe('rightco')
})
