import type { Suggestion } from '../api/cofounders'
import { PersonName } from './PersonName'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  suggestions: Suggestion[]
  searching: boolean
  disabled: boolean
  onSearch: () => void
  onOpen: (personId: string) => void
}

export function SuggestionList({ suggestions, searching, disabled, onSearch, onOpen }: Props) {
  const isEmpty = suggestions.length === 0
  return (
    <section className="people">
      <h2>{isEmpty ? 'Find the right person' : 'Your best matches'}</h2>
      {isEmpty && (
        <p>Your agent compares your profile with other people and suggests the best five.</p>
      )}
      {searching ? (
        <>
          <p className="muted">Reading every profile. This can take a minute.</p>
          <ThinkingLine label="Searching" />
        </>
      ) : (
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
      )}
      <button className="primary" onClick={onSearch} disabled={disabled}>
        {isEmpty ? 'Search' : 'Search again'}
      </button>
    </section>
  )
}
