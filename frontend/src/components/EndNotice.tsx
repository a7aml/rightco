interface Props {
  completed: boolean
  onStartOver: () => void
}

export function EndNotice({ completed, onStartOver }: Props) {
  return (
    <div className="notice">
      <p>
        {completed
          ? 'This conversation is finished, and everything is saved.'
          : 'You stopped here, and everything is saved. Send a message to continue.'}
      </p>
      <button className="link" onClick={onStartOver}>
        Leave this conversation and start a new one
      </button>
    </div>
  )
}
