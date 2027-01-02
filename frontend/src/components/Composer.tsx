import { Mic } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { KeyboardEvent, SubmitEvent } from 'react'
import { useIsDemo } from '../demo'

export const MAX_LENGTH = 4000

export interface Draft {
  text: string
  setText: (update: (text: string) => string) => void
}

interface Props {
  draft: Draft
  /** Blocks sending, while the user can keep typing. */
  locked: boolean
  savingNotes?: boolean
  /** The last message was not sent, and is back in the box. */
  failed?: boolean
  onSend: (content: string) => Promise<boolean>
  /** Left out where only typing is possible. */
  onOpenVoice?: () => void
}

export function Composer({ draft, locked, savingNotes, failed, onSend, onOpenVoice }: Props) {
  const isDemo = useIsDemo()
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
          placeholder="Write a message"
          rows={2}
          maxLength={MAX_LENGTH}
          value={draft.text}
          onChange={({ target }) => draft.setText(() => target.value)}
          onKeyDown={handleKeyDown}
        />
        {onOpenVoice && isDemo && (
          <button
            className="voice-button"
            type="button"
            aria-label="Voice is available in the full version"
            aria-disabled
          >
            <Mic />
          </button>
        )}
        {onOpenVoice && !isDemo && (
          <button
            className="voice-button"
            type="button"
            aria-label="Talk instead of typing"
            disabled={locked}
            onClick={onOpenVoice}
          >
            <Mic />
          </button>
        )}
        <button className="primary" type="submit" disabled={locked || !draft.text.trim()}>
          {failed ? 'Try again' : 'Send'}
        </button>
      </div>
      <p className="muted">{savingNotes && 'Saving notes. You can keep typing.'}</p>
    </form>
  )
}
