import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'
import { GREETING, conversation, failure, mockServer, resetBrowser } from './testServer'

const TRANSCRIBE = 'POST /conversations/abc/transcription'
const SEND = 'POST /conversations/abc/messages'
const REPLY = { id: 3, role: 'agent', content: 'Why bakeries?' }

const stopTrack = vi.fn()
const speak = vi.fn()

class FakeRecorder {
  static latest: FakeRecorder
  static isTypeSupported = () => true
  state = 'inactive'
  mimeType = 'audio/webm;codecs=opus'
  constructor() {
    FakeRecorder.latest = this
  }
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

const LISTENING = { name: 'Listening. Press Submit when you finish' }
const findListeningOrb = () => screen.findByRole<HTMLButtonElement>('button', LISTENING)
const submitButton = () => screen.getByRole<HTMLButtonElement>('button', { name: 'Submit' })

async function finishSpeaking() {
  await findListeningOrb()
  fireEvent.click(submitButton())
}

const findWords = () => screen.findByLabelText<HTMLTextAreaElement>('What you said')
const click = (name: string) => {
  const voice = within(screen.getByRole('dialog', { name: 'Voice chat' }))
  fireEvent.click(voice.getByRole('button', { name }))
}
const chatBox = () => screen.getByLabelText<HTMLTextAreaElement>('Your message')

const done = () =>
  new Response(
    `${JSON.stringify({ type: 'done', reply: { status: 'active', message: REPLY } })}\n`,
  )

test('a spoken answer is checked, corrected and sent, and the reply is read aloud once', async () => {
  const sent: unknown[] = []
  await openVoice({
    [TRANSCRIBE]: (body, headers) => {
      sent.push(body instanceof Blob, headers['Content-Type'])
      return Response.json({ content: 'A bakery nap' })
    },
    [SEND]: (body) => {
      sent.push(body)
      return done()
    },
  })
  await finishSpeaking()
  const words = await findWords()
  expect(words.value).toBe('A bakery nap')
  expect(sent).toHaveLength(2)
  fireEvent.change(words, { target: { value: 'A bakery app' } })
  click('Send')
  await waitFor(() => expect(speak).toHaveBeenCalled())
  expect(sent).toEqual([true, 'audio/webm;codecs=opus', { content: 'A bakery app' }])
  expect(speak.mock.calls.map(([utterance]) => utterance.text)).toEqual(['Why bakeries?'])
  expect(stopTrack).toHaveBeenCalled()
  screen.getByRole('button', { name: 'Tap to interrupt' })
  expect(submitButton().disabled).toBe(true)
})

test('closing turns the microphone off and sends nothing', async () => {
  const server = await openVoice()
  await findListeningOrb()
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
  await findListeningOrb()
  expect(screen.queryByText('We did not catch that.')).toBeNull()
})

test('a blocked microphone is explained', async () => {
  allowMicrophone(() => Promise.reject(new Error('denied')))
  await openVoice()
  await screen.findByText(/could not use your microphone/)
})

test('words that could not be sent can be sent again', async () => {
  await openVoice({
    [TRANSCRIBE]: () => Response.json({ content: 'A bakery app' }),
    [SEND]: () => failure(429, 'Too many messages.'),
    'GET /conversations/abc': () => conversation('active', GREETING),
  })
  await finishSpeaking()
  await findWords()
  click('Send')
  await waitFor(() => expect(screen.getAllByText('Too many messages.').length).toBeGreaterThan(0))
  expect((await findWords()).value).toBe('A bakery app')
  // Longer than the pause before a reply is read aloud.
  await new Promise((resolve) => setTimeout(resolve, 700))
  expect(speak).not.toHaveBeenCalled()
})

test('unsent words move to the chat box when the screen closes', async () => {
  const server = await openVoice({
    [TRANSCRIBE]: () => Response.json({ content: 'A bakery app' }),
  })
  await finishSpeaking()
  await findWords()
  click('Close')
  await waitFor(() => expect(chatBox().value).toBe('A bakery app'))
  expect(server.calls).not.toContain(SEND)
})

test('recording again drops the old words', async () => {
  await openVoice({ [TRANSCRIBE]: () => Response.json({ content: 'A bakery app' }) })
  await finishSpeaking()
  await findWords()
  click('Record again')
  await findListeningOrb()
  expect(screen.queryByLabelText('What you said')).toBeNull()
  click('Close')
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(chatBox().value).toBe('')
})

test('the time limit ends the recording but waits for Submit', async () => {
  const server = await openVoice({
    [TRANSCRIBE]: () => Response.json({ content: 'A bakery app' }),
  })
  expect((await findListeningOrb()).disabled).toBe(true)
  act(() => FakeRecorder.latest.stop())
  await screen.findByRole('button', { name: 'Time is up. Press Submit to see your words' })
  expect(server.calls).not.toContain(TRANSCRIBE)
  fireEvent.click(submitButton())
  await findWords()
})
