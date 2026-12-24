interface Props {
  busy: boolean
  onStart: () => void
}

export function Welcome({ busy, onStart }: Props) {
  return (
    <section className="welcome">
      <h1>Find the co-founder you actually need.</h1>
      <p>
        It starts with a conversation about you, your project and what you want from it. Take your
        time. You can leave and pick it up again in this browser.
      </p>
      <button className="primary" onClick={onStart} disabled={busy}>
        Start talking
      </button>
    </section>
  )
}
