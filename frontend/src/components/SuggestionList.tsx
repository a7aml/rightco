import type { Suggestion } from '../api/cofounders'
import { PersonName } from './PersonName'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  suggestions: Suggestion[]
  searching: boolean
  onOpen: (personId: string) => void
}

export function SuggestionList({ suggestions, searching, onOpen }: Props) {
  if (searching) {
    return (
      <div className="people">
        <p className="muted">Reading every profile. This can take a minute.</p>
        <ThinkingLine label="Searching" />
      </div>
    )
  }
  if (suggestions.length === 0) return null
  return (
    <section className="people">
      <h2>Your best matches</h2>
      <ol>
        {suggestions.map(({ person, reason, concern }) => (
          <li key={person.id}>
            <h3>
              <PersonName person={person} />
            </h3>
            <p>{reason}</p>
            <p className="muted">To talk about: {concern}</p>
            <button
              className="link"
              aria-label={`See ${person.name}'s profile`}
              onClick={() => onOpen(person.id)}
            >
              See profile
            </button>
          </li>
        ))}
      </ol>
    </section>
  )
}
