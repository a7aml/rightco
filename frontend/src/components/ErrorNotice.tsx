interface Props {
  message: string
  onRetry?: () => void
}

export function ErrorNotice({ message, onRetry }: Props) {
  return (
    <div className="error" role="alert">
      <p>{message}</p>
      {onRetry && (
        <button className="link" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  )
}
