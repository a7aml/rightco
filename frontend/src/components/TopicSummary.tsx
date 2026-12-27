import type { AnimationEvent } from 'react'

interface Props {
  text: string
  understood: boolean
  /** Learned just now, so it is worth animating. */
  fresh: boolean
  /** The animation has ended and must not play again. */
  onPlayed: () => void
}

export function TopicSummary({ text, understood, fresh, onPlayed }: Props) {
  function handleEnd(event: AnimationEvent) {
    if (event.animationName === (understood ? 'marker-sweep' : 'appear')) onPlayed()
  }

  return (
    <p className={fresh ? 'learned' : undefined} onAnimationEnd={handleEnd}>
      {understood ? <mark>{text}</mark> : text}
    </p>
  )
}
