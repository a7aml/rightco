import type { CofoundersState } from '../hooks/useCofounders'
import type { Drafts } from '../hooks/useDrafts'
import { CofoundersPage } from './CofoundersPage'
import { ConnectionList } from './ConnectionList'
import { Missing } from './Missing'

interface Props {
  state: CofoundersState
  drafts: Drafts
}

export function ConnectionsPage({ state, drafts }: Props) {
  return (
    <CofoundersPage title="Connections" state={state} drafts={drafts}>
      {({ connections, suggestions }, open, openChat) =>
        connections.length === 0 ? (
          <Missing href="#find" action="Find a co-founder">
            You have no connections yet, because you have not contacted anyone.
          </Missing>
        ) : (
          <ConnectionList
            connections={connections}
            suggestions={suggestions}
            onOpen={open}
            onOpenChat={openChat}
          />
        )
      }
    </CofoundersPage>
  )
}
