import { useEffect, useRef, useState } from 'react'
import { transcribe } from '../api/conversations'
import { messageOf } from '../errors'
import type { ConversationState } from '../hooks/useConversation'
import { useRecorder } from '../hooks/useRecorder'
import { useSpeech } from '../hooks/useSpeech'
import type { Draft } from './Composer'
import { ErrorNotice } from './ErrorNotice'
import { HandoverNotice } from './HandoverNotice'
import { VoiceOrb } from './VoiceOrb'
import type { VoicePhase } from './VoiceOrb'
import { VoiceReview } from './VoiceReview'

const LABELS: Record<VoicePhase, string> = {
  ready: 'Tap to speak',
  listening: 'Listening. Press Submit when you finish',
  thinking: 'One moment',
  speaking: 'Tap to interrupt',
}

interface Props {
  chat: ConversationState
  draft: Draft
  /** Nothing more can be said. */
  ended: boolean
  onClose: () => void
}

/** A full-screen spoken version of the chat. It opens listening. */
export function VoiceMode({ chat, draft, ended, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const isOpen = useRef(false)
  const [transcribing, setTranscribing] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const submitted = useRef(false)
  // A recording that reached the time limit waits here until the user presses Submit.
  const [unsent, setUnsent] = useState<Blob | null>(null)
  /** What the user said, while they check it. */
  const [words, setWords] = useState<string | null>(null)
  const latestWords = useRef(words)

  const { conversation, busy, waiting, partialReply } = chat
  const messages = conversation?.messages ?? []
  const lastReply = messages.findLast((message) => message.role === 'agent')
  const reply = waiting ? partialReply : (lastReply?.content ?? '')
  const handover = waiting ? undefined : lastReply?.handover
  // After a failed send the previous question returns, and must not be read out again.
  const speech = useSpeech(chat.error ? '' : reply)
  const recorder = useRecorder((audio) => (submitted.current ? void showWords(audio) : setUnsent(audio)))
  const { start, cancel } = recorder
  const isCompleted = conversation?.status === 'completed'
  const [wasCompleted] = useState(isCompleted)
  const phase = findPhase()
  const canSubmit = phase === 'listening' || unsent !== null

  useEffect(() => {
    latestWords.current = words
  })

  useEffect(() => {
    // Runs however the screen goes away, including the browser's back button.
    return () => {
      if (latestWords.current?.trim()) keepInChatBox(latestWords.current.trim())
    }
    // Only when leaving. The draft's updater works from any render.
    // oxlint-disable-next-line react/exhaustive-deps
  }, [])

  useEffect(() => {
    isOpen.current = true
    const element = dialog.current!
    if (!element.open) element.showModal()
    void start()
    return () => {
      isOpen.current = false
      cancel()
    }
  }, [start, cancel])

  function findPhase(): VoicePhase {
    if (recorder.stream) return 'listening'
    if (speech.speaking) return 'speaking'
    return transcribing || busy ? 'thinking' : 'ready'
  }

  function findLabel() {
    if (words !== null) return 'Check your words, then press Send'
    if (unsent) return 'Time is up. Press Submit to see your words'
    if (phase !== 'ready' || !isCompleted || wasCompleted) return LABELS[phase]
    return ended
      ? 'We are done. Close to continue'
      : 'Your profile is ready. Close to see it, or tap to speak'
  }

  async function showWords(audio: Blob) {
    if (!conversation) return
    setTranscribing(true)
    try {
      const { content } = await transcribe(conversation.id, audio)
      if (isOpen.current) setWords(content)
    } catch (error) {
      setFailure(messageOf(error))
    } finally {
      setTranscribing(false)
    }
  }

  function keepInChatBox(text: string) {
    draft.setText((typed) => (typed ? `${typed}\n${text}` : text))
  }

  function record() {
    setFailure(null)
    setWords(null)
    submitted.current = false
    void start()
  }

  function handleTap() {
    speech.stop()
    // An interrupted reply may still be saving its notes, and nothing can be sent until then.
    if (!busy) record()
  }

  function handleSubmit() {
    submitted.current = true
    if (!unsent) return recorder.finish()
    setUnsent(null)
    void showWords(unsent)
  }

  async function handleSend() {
    const text = words?.trim()
    if (!text) return
    setWords(null)
    if (await chat.send(text)) return
    if (isOpen.current) setWords(text)
    else keepInChatBox(text)
  }

  const error = failure ?? recorder.error ?? chat.error
  const canRetry = !failure && !recorder.error && waiting
  const label = findLabel()

  return (
    <dialog ref={dialog} className="voice on-navy" aria-label="Voice chat" onClose={onClose}>
      <button className="link" onClick={() => dialog.current?.close()}>
        Close
      </button>
      <p className="voice-reply" aria-live="polite" aria-busy={busy}>
        {reply}
      </p>
      {handover && handover !== 'none' && <HandoverNotice handover={handover} />}
      {words === null && (
        <VoiceOrb
          phase={phase}
          label={label}
          stream={recorder.stream}
          disabled={
            canSubmit || phase === 'thinking' || (phase === 'ready' && (ended || waiting))
          }
          onClick={handleTap}
        />
      )}
      <p className="voice-label" role="status">
        {label}
      </p>
      {words === null ? (
        <button className="primary" type="button" disabled={!canSubmit} onClick={handleSubmit}>
          Submit
        </button>
      ) : (
        <VoiceReview
          text={words}
          onChange={setWords}
          onSend={() => void handleSend()}
          onRecordAgain={record}
        />
      )}
      {error && <ErrorNotice message={error} onRetry={canRetry ? chat.retry : undefined} />}
      <p className="voice-note">
        Your speech is turned into text by OpenAI, and we do not keep the recording. The voice you
        hear is computer-generated.
      </p>
    </dialog>
  )
}
