import type { CofoundersState } from '../hooks/useCofounders'
import type { Drafts } from '../hooks/useDrafts'
import { CofoundersPage } from './CofoundersPage'
import { ConnectionList } from './ConnectionList'
import { Missing } from './Missing'

interface Props {
  state: CofoundersState
  drafts: Drafts
  openId: string | null
}

export function ConnectionsPage(props: Props) {
  return (
    <CofoundersPage page="connections" title="Connections" {...props}>
      {({ connections, suggestions }, openInterview) =>
        connections.length === 0 ? (
          <Missing href="#find" action="Find a co-founder" title="No connections yet">
            Everyone you contact, and everyone who contacts you, will be here.
          </Missing>
        ) : (
          <ConnectionList
            connections={connections}
            suggestions={suggestions}
            onOpenInterview={openInterview}
          />
        )
      }
    </CofoundersPage>
  )
}
