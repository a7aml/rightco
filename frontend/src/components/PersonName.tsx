import type { Person } from '../api/cofounders'

export function PersonName({ person }: { person: Person }) {
  return (
    <>
      {person.name} {person.is_mock && <span className="mock">Sample</span>}
    </>
  )
}
