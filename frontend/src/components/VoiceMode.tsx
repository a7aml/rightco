import { useEffect, useRef, useState } from 'react'
import { transcribe } from '../api/conversations'
import { messageOf } from '../errors'
import type { ConversationState } from '../hooks/useConversation'
import { useRecorder } from '../hooks/useRecorder'
import { useSpeech } from '../hooks/useSpeech'
import type { Draft } from './Composer'
import { ErrorNotice } from './ErrorNotice'
import { VoiceOrb } from './VoiceOrb'
import type { VoicePhase } from './VoiceOrb'

const LABELS: Record<VoicePhase, string> = {
  ready: 'Tap to speak',
  listening: 'Listening. Tap when you finish',
  thinking: 'One moment',
  speaking: 'Tap to interrupt',
}

interface Props {
  chat: ConversationState
  draft: Draft
  onClose: () => void
}

/** A full-screen spoken version of the chat. It opens listening. */
export function VoiceMode({ chat, draft, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const isOpen = useRef(false)
  const [transcribing, setTranscribing] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)

  const { conversation, busy, waiting, partialReply } = chat
  const messages = conversation?.messages ?? []
  const reply = waiting
    ? partialReply
    : (messages.findLast((message) => message.role === 'agent')?.content ?? '')
  const speech = useSpeech(reply)
  const recorder = useRecorder(sendRecording)
  const { start, cancel } = recorder
  const isCompleted = conversation?.status === 'completed'
  const phase = findPhase()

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

  async function sendRecording(audio: Blob) {
    if (!conversation) return
    setTranscribing(true)
    try {
      const { content } = await transcribe(conversation.id, audio)
      if (!isOpen.current) return
      setTranscribing(false)
      if (!(await chat.send(content))) {
        draft.setText((typed) => (typed ? `${typed}\n${content}` : content))
      }
    } catch (error) {
      setFailure(messageOf(error))
    } finally {
      setTranscribing(false)
    }
  }

  function handleTap() {
    if (phase === 'listening') return recorder.finish()
    speech.stop()
    // An interrupted reply may still be saving its notes, and nothing can be sent until then.
    if (busy) return
    setFailure(null)
    void start()
  }

  const error = failure ?? recorder.error ?? chat.error
  const canRetry = !failure && !recorder.error && waiting
  const label = isCompleted && phase === 'ready' ? 'We are done. Close to continue' : LABELS[phase]

  return (
    <dialog ref={dialog} className="voice on-navy" aria-label="Voice chat" onClose={onClose}>
      <button className="link" onClick={() => dialog.current?.close()}>
        Close
      </button>
      <p className="voice-reply" aria-live="polite" aria-busy={busy}>
        {reply}
      </p>
      <VoiceOrb
        phase={phase}
        label={label}
        stream={recorder.stream}
        disabled={phase === 'thinking' || (phase === 'ready' && (isCompleted || waiting))}
        onClick={handleTap}
      />
      <p className="voice-label" role="status">
        {label}
      </p>
      {error && <ErrorNotice message={error} onRetry={canRetry ? chat.retry : undefined} />}
      <p className="voice-note">
        Your speech is turned into text by OpenAI, and we do not keep the recording. The voice you
        hear is computer-generated.
      </p>
    </dialog>
  )
}
