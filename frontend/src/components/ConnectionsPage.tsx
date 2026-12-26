import type { CofoundersState } from '../hooks/useCofounders'
import { CofoundersPage } from './CofoundersPage'
import { ConnectionList } from './ConnectionList'

export function ConnectionsPage({ state }: { state: CofoundersState }) {
  return (
    <CofoundersPage title="Connections" state={state}>
      {({ connections }, open) =>
        connections.length === 0 ? (
          <div className="missing">
            <p>You have no connections yet, because you have not contacted anyone.</p>
            <a className="primary" href="#find">
              Find a co-founder
            </a>
          </div>
        ) : (
          <ConnectionList connections={connections} onOpen={open} />
        )
      }
    </CofoundersPage>
  )
}
