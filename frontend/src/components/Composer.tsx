import { useEffect, useRef } from 'react'
import type { KeyboardEvent, SubmitEvent } from 'react'

export const MAX_LENGTH = 4000

export interface Draft {
  text: string
  setText: (update: (text: string) => string) => void
}

interface Props {
  draft: Draft
  /** Blocks sending, while the user can keep typing. */
  locked: boolean
  savingNotes: boolean
  onSend: (content: string) => Promise<boolean>
  onOpenVoice: () => void
}

export function Composer({ draft, locked, savingNotes, onSend, onOpenVoice }: Props) {
  const input = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    input.current?.focus()
  }, [])

  async function submit() {
    const content = draft.text.trim()
    if (!content || locked) return
    draft.setText(() => '')
    input.current?.focus()
    if (await onSend(content)) return
    draft.setText((typed) => (typed ? `${content}\n${typed}` : content))
  }

  function handleSubmit(event: SubmitEvent) {
    event.preventDefault()
    void submit()
  }

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) return
    event.preventDefault()
    void submit()
  }

  return (
    <form className="composer" onSubmit={handleSubmit}>
      <div className="writing-box">
        <textarea
          ref={input}
          aria-label="Your message"
          placeholder="Write your answer"
          rows={2}
          maxLength={MAX_LENGTH}
          value={draft.text}
          onChange={({ target }) => draft.setText(() => target.value)}
          onKeyDown={handleKeyDown}
        />
        <button
          className="voice-button"
          type="button"
          aria-label="Talk instead of typing"
          disabled={locked}
          onClick={onOpenVoice}
        >
          <MicrophoneIcon />
        </button>
        <button className="primary" type="submit" disabled={locked || !draft.text.trim()}>
          Send
        </button>
      </div>
      <p className="muted">{savingNotes && 'Saving notes. You can keep typing.'}</p>
    </form>
  )
}

function MicrophoneIcon() {
  return (
    <svg
      width="22"
      height="22"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      aria-hidden="true"
    >
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
    </svg>
  )
}
