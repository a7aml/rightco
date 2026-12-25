interface Props {
  onStartOver: () => void
}

export function EndNotice({ onStartOver }: Props) {
  return (
    <div className="notice">
      <p>You stopped here, and everything is saved. Send a message to continue.</p>
      <button className="link" onClick={onStartOver}>
        Leave this conversation and start a new one
      </button>
    </div>
  )
}
