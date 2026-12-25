interface Props {
  onStartOver: () => void
}

export function EndNotice({ onStartOver }: Props) {
  return (
    <div className="notice">
      <p>You stopped here, and everything is saved. Send a message to continue.</p>
      <button className="link" onClick={onStartOver}>
        Start a new conversation
      </button>
    </div>
  )
}
