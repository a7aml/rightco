import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, SubmitEvent } from 'react'

const MAX_LENGTH = 4000

interface Props {
  disabled: boolean
  onSend: (content: string) => Promise<boolean>
}

export function Composer({ disabled, onSend }: Props) {
  const [draft, setDraft] = useState('')
  const input = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    if (!disabled) input.current?.focus()
  }, [disabled])

  async function submit() {
    const content = draft.trim()
    if (!content || disabled) return
    setDraft('')
    if (!(await onSend(content))) setDraft(content)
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
        disabled={disabled}
        onChange={(event) => setDraft(event.target.value)}
        onKeyDown={handleKeyDown}
      />
      <button className="primary" type="submit" disabled={disabled || !draft.trim()}>
        Send
      </button>
    </form>
  )
}
