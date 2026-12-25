import { Headline } from './Headline'

const STEPS = [
  { title: 'Talk', text: 'Answer one question at a time, in your own words.' },
  { title: 'See your real need', text: 'Find out who you actually need, and why.' },
  { title: 'Meet your match', text: 'Get introduced to the right person.' },
]

interface Props {
  hasConversation: boolean
  onOpenChat: () => void
}

export function HomePage({ hasConversation, onOpenChat }: Props) {
  return (
    <div className="home">
      <header>
        <span className="brand">Rightco</span>
      </header>
      <main>
        <Headline />
        <p className="lead">
          Talk to an AI agent that gets to know you, challenges your thinking, and finds the right
          person.
        </p>
        <button className="primary" onClick={onOpenChat}>
          {hasConversation ? 'Continue' : 'Start talking'}
        </button>
        <ol className="steps">
          {STEPS.map((step) => (
            <li key={step.title}>
              <h2>{step.title}</h2>
              <p>{step.text}</p>
            </li>
          ))}
        </ol>
      </main>
    </div>
  )
}
