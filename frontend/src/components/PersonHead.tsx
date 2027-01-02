import type { ReactNode } from 'react'
import type { Person } from '../api/cofounders'
import { Avatar } from './Avatar'
import { PersonName } from './PersonName'

interface Props {
  person: Person
  heading: 'h2' | 'h3'
  children?: ReactNode
}

/** Who somebody is, at first sight. */
export function PersonHead({ person, heading: Heading, children }: Props) {
  return (
    <>
      <div className="person-head">
        <Avatar name={person.name} />
        <Heading>
          <PersonName person={person} />
        </Heading>
        {children}
      </div>
      {person.experience && <p className="experience">{person.experience}</p>}
    </>
  )
}
