import type { SubmitEvent } from 'react'
import { MAX_LENGTH } from './Composer'

interface Props {
  text: string
  onChange: (text: string) => void
  onSend: () => void
  onRecordAgain: () => void
}

/** What the user said, as text they can correct before it is sent. */
export function VoiceReview({ text, onChange, onSend, onRecordAgain }: Props) {
  function handleSubmit(event: SubmitEvent) {
    event.preventDefault()
    onSend()
  }

  return (
    <form className="voice-review" onSubmit={handleSubmit}>
      <textarea
        aria-label="What you said"
        rows={3}
        maxLength={MAX_LENGTH}
        value={text}
        onChange={({ target }) => onChange(target.value)}
      />
      <button className="link" type="button" onClick={onRecordAgain}>
        Record again
      </button>
      <button className="primary" type="submit" disabled={!text.trim()}>
        Send
      </button>
    </form>
  )
}
