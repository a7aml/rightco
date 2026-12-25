import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, SubmitEvent } from 'react'

const MAX_LENGTH = 4000

interface Props {
  /** Blocks sending, while the user can keep typing. */
  locked: boolean
  savingNotes: boolean
  onSend: (content: string) => Promise<boolean>
}

export function Composer({ locked, savingNotes, onSend }: Props) {
  const [draft, setDraft] = useState('')
  const input = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    input.current?.focus()
  }, [])

  async function submit() {
    const content = draft.trim()
    if (!content || locked) return
    setDraft('')
    input.current?.focus()
    if (await onSend(content)) return
    setDraft((typed) => (typed ? `${content}\n${typed}` : content))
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
      <textarea
        ref={input}
        aria-label="Your message"
        placeholder="Write your answer"
        rows={2}
        maxLength={MAX_LENGTH}
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        onKeyDown={handleKeyDown}
      />
      <button className="primary" type="submit" disabled={locked || !draft.trim()}>
        Send
      </button>
      <p className="muted">{savingNotes && 'Saving notes. You can keep typing.'}</p>
    </form>
  )
}
