import type { ReactNode } from 'react'
import type { Suggestion } from '../api/cofounders'
import { Avatar } from './Avatar'
import { PersonName } from './PersonName'
import { StillUnknown } from './StillUnknown'
import { ThinkingLine } from './ThinkingLine'

interface Props {
  suggestions: Suggestion[]
  searching: boolean
  /** The button that searches again. */
  children: ReactNode
}

export function SuggestionList({ suggestions, searching, children }: Props) {
  return (
    <section className="people">
      {suggestions.length > 0 && (
        <div className="people-head">
          <h2>Your best matches</h2>
          {children}
        </div>
      )}
      {searching ? (
        <>
          <p className="muted">Reading every profile. This takes about 30 seconds.</p>
          <ThinkingLine label="Searching" />
        </>
      ) : (
        <ol className="cards">
          {suggestions.map(({ person, reason, concern }) => (
            <li key={person.id} className="card">
              <div className="person-head">
                <Avatar name={person.name} />
                <h3>
                  <PersonName person={person} />
                </h3>
              </div>
              <p>{reason}</p>
              <StillUnknown text={concern} />
              <a
                className="primary"
                href={`#find/${person.id}`}
                aria-label={`See profile: ${person.name}`}
              >
                See profile
              </a>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
