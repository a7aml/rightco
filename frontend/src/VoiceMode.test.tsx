import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'
import { GREETING, conversation, failure, mockServer, resetBrowser } from './testServer'

const TRANSCRIBE = 'POST /conversations/abc/transcription'
const SEND = 'POST /conversations/abc/messages'
const REPLY = { id: 3, role: 'agent', content: 'Why bakeries?' }

const stopTrack = vi.fn()
const speak = vi.fn()

class FakeRecorder {
  static isTypeSupported = () => true
  state = 'inactive'
  mimeType = 'audio/webm;codecs=opus'
  ondataavailable?: (event: { data: Blob }) => void
  onstop = () => {}
  start() {
    this.state = 'recording'
  }
  stop() {
    this.state = 'inactive'
    this.ondataavailable?.({ data: new Blob(['sound']) })
    this.onstop()
  }
}

class FakeAudioContext {
  createAnalyser = () => ({ fftSize: 8, getByteTimeDomainData: () => {} })
  createMediaStreamSource = () => ({ connect: () => {} })
  close = async () => {}
}

function allowMicrophone(getUserMedia: () => Promise<unknown>) {
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia } })
}

beforeEach(() => {
  vi.clearAllMocks()
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  allowMicrophone(async () => ({ getTracks: () => [{ stop: stopTrack }] }))
  vi.stubGlobal('MediaRecorder', FakeRecorder)
  vi.stubGlobal('AudioContext', FakeAudioContext)
  vi.stubGlobal('SpeechSynthesisUtterance', function (this: { text: string }, text: string) {
    this.text = text
  })
  vi.stubGlobal('speechSynthesis', { speak, cancel: () => {}, getVoices: () => [] })
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

async function openVoice(routes: Parameters<typeof mockServer>[0] = {}) {
  resetBrowser({ hash: '#chat' })
  const server = mockServer({
    'GET /conversations/current': () => conversation('active', GREETING),
    ...routes,
  })
  render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Talk instead of typing' }))
  return server
}

const finishSpeaking = async () =>
  fireEvent.click(await screen.findByRole('button', { name: 'Listening. Tap when you finish' }))

const done = () =>
  new Response(
    `${JSON.stringify({ type: 'done', reply: { status: 'active', message: REPLY } })}\n`,
  )

test('a spoken answer is sent to the agent and the reply is read aloud once', async () => {
  const sent: unknown[] = []
  await openVoice({
    [TRANSCRIBE]: (body, headers) => {
      sent.push(body instanceof Blob, headers['Content-Type'])
      return Response.json({ content: 'A bakery app' })
    },
    [SEND]: (body) => {
      sent.push(body)
      return done()
    },
  })
  await finishSpeaking()
  await waitFor(() => expect(speak).toHaveBeenCalled())
  expect(sent).toEqual([true, 'audio/webm;codecs=opus', { content: 'A bakery app' }])
  expect(speak.mock.calls.map(([utterance]) => utterance.text)).toEqual(['Why bakeries?'])
  expect(stopTrack).toHaveBeenCalled()
  screen.getByRole('button', { name: 'Tap to interrupt' })
})

test('closing turns the microphone off and sends nothing', async () => {
  const server = await openVoice()
  await screen.findByRole('button', { name: 'Listening. Tap when you finish' })
  fireEvent.click(screen.getByRole('button', { name: 'Close' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(stopTrack).toHaveBeenCalled()
  expect(server.calls).not.toContain(TRANSCRIBE)
})

test('a failed transcription is explained and the user can speak again', async () => {
  await openVoice({ [TRANSCRIBE]: () => failure(422, 'We did not catch that.') })
  await finishSpeaking()
  await screen.findByText('We did not catch that.')
  fireEvent.click(screen.getByRole('button', { name: 'Tap to speak' }))
  await screen.findByRole('button', { name: 'Listening. Tap when you finish' })
  expect(screen.queryByText('We did not catch that.')).toBeNull()
})

test('a blocked microphone is explained', async () => {
  allowMicrophone(() => Promise.reject(new Error('denied')))
  await openVoice()
  await screen.findByText(/could not use your microphone/)
})

test('words that could not be sent are kept in the chat box', async () => {
  await openVoice({
    [TRANSCRIBE]: () => Response.json({ content: 'A bakery app' }),
    [SEND]: () => failure(429, 'Too many messages.'),
    'GET /conversations/abc': () => conversation('active', GREETING),
  })
  await finishSpeaking()
  await waitFor(() => expect(screen.getAllByText('Too many messages.').length).toBeGreaterThan(0))
  expect((screen.getByLabelText('Your message') as HTMLTextAreaElement).value).toBe('A bakery app')
})
