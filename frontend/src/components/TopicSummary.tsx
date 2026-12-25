import { useState } from 'react'
import type { AnimationEvent } from 'react'

interface Props {
  text: string
  understood: boolean
  /** Learned just now, so it is worth animating. */
  fresh: boolean
}

export function TopicSummary({ text, understood, fresh }: Props) {
  // Remembered because reopening the panel would otherwise play the animation again.
  const [played, setPlayed] = useState(false)

  function handleEnd(event: AnimationEvent) {
    if (event.animationName === (understood ? 'marker-sweep' : 'appear')) setPlayed(true)
  }

  return (
    <p className={fresh && !played ? 'learned' : undefined} onAnimationEnd={handleEnd}>
      {understood ? <mark>{text}</mark> : text}
    </p>
  )
}
