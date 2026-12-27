interface Props {
  name: string
  large?: boolean
}

/** The initials only repeat the name beside them, so screen readers skip them. */
export function Avatar({ name, large }: Props) {
  const words = name.split(' ').filter(Boolean)
  const initials = [words[0], ...words.slice(1).slice(-1)].map((word) => word[0].toUpperCase())
  return (
    <span className={`avatar ${large ? 'large' : ''}`} aria-hidden="true">
      {initials}
    </span>
  )
}
