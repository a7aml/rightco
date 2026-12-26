import type { CofoundersState } from '../hooks/useCofounders'
import type { ConversationState } from '../hooks/useConversation'
import type { ProfileState } from '../hooks/useProfile'
import { CofoundersPage } from './CofoundersPage'
import { ReadyProfile } from './ReadyProfile'
import { SuggestionList } from './SuggestionList'

interface Props {
  state: CofoundersState
  chat: ConversationState
  profile: ProfileState
}

export function FindPage({ state, chat, profile }: Props) {
  const { busy, search } = state

  return (
    <CofoundersPage title="Find a co-founder" state={state}>
      {({ suggestions, connections }, open) => {
        const cofounder = connections.find((connection) => connection.status === 'accepted')
        if (cofounder) {
          return (
            <div className="missing">
              <p>You and {cofounder.person.name} are co-founders, so your search is finished.</p>
              <a className="primary" href="#connections">
                See your connections
              </a>
            </div>
          )
        }
        return (
          <>
            <ReadyProfile chat={chat} state={profile}>
              {suggestions.length === 0 && (
                <p>Your agent compares your profile with other people and suggests the best five.</p>
              )}
              <button className="primary" onClick={search} disabled={busy !== null}>
                {suggestions.length === 0 ? 'Search' : 'Search again'}
              </button>
            </ReadyProfile>
            <SuggestionList
              suggestions={suggestions}
              searching={busy === 'search'}
              onOpen={open}
            />
          </>
        )
      }}
    </CofoundersPage>
  )
}
