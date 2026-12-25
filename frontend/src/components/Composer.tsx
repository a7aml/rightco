import { useEffect, useRef } from 'react'
import type { KeyboardEvent, SubmitEvent } from 'react'

const MAX_LENGTH = 4000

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
}

export function Composer({ draft, locked, savingNotes, onSend }: Props) {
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
        <button className="primary" type="submit" disabled={locked || !draft.text.trim()}>
          Send
        </button>
      </div>
      <p className="muted">{savingNotes && 'Saving notes. You can keep typing.'}</p>
    </form>
  )
}
