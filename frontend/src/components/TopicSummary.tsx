interface Props {
  text: string
  /** Learned just now, so it is worth pointing out. */
  fresh: boolean
  /** The animation has ended and must not play again. */
  onPlayed: () => void
}

export function TopicSummary({ text, fresh, onPlayed }: Props) {
  return (
    <p className={fresh ? 'learned' : undefined} onAnimationEnd={onPlayed}>
      {text}
    </p>
  )
}
