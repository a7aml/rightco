import type { Connection, Suggestion } from '../api/cofounders'
import { ConnectionCard } from './ConnectionCard'

interface Props {
  connections: Connection[]
  suggestions: Suggestion[]
  onOpenInterview: (personId: string) => void
}

export function ConnectionList({ connections, suggestions, onOpenInterview }: Props) {
  const reasonFor = (personId: string) =>
    suggestions.find((suggestion) => suggestion.person.id === personId)?.reason

  return (
    <ul className="cards">
      {connections.map((connection) => (
        <ConnectionCard
          key={connection.id}
          connection={connection}
          reason={reasonFor(connection.person.id)}
          onOpenInterview={() => onOpenInterview(connection.person.id)}
        />
      ))}
    </ul>
  )
}
