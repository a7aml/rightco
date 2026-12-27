import { firstName } from '../api/cofounders'
import type { CofoundersState } from '../hooks/useCofounders'
import type { ConversationState } from '../hooks/useConversation'
import type { Drafts } from '../hooks/useDrafts'
import type { ProfileState } from '../hooks/useProfile'
import { CofoundersPage } from './CofoundersPage'
import { Missing } from './Missing'
import { ReadyProfile } from './ReadyProfile'
import { SuggestionList } from './SuggestionList'

interface Props {
  state: CofoundersState
  drafts: Drafts
  chat: ConversationState
  profile: ProfileState
  openId: string | null
}

export function FindPage({ state, drafts, chat, profile, openId }: Props) {
  const { busy, search } = state

  return (
    <CofoundersPage
      page="find"
      title="Find a co-founder"
      state={state}
      drafts={drafts}
      openId={openId}
    >
      {({ suggestions, connections }) => {
        const cofounder = connections.find((connection) => connection.status === 'accepted')
        if (cofounder) {
          return (
            <Missing href="#connections" action="See your connections">
              You and {firstName(cofounder.person.name)} are co-founders, so your search is finished.
            </Missing>
          )
        }
        const isFirst = suggestions.length === 0
        return (
          <>
            <ReadyProfile chat={chat} state={profile}>
              {isFirst && (
                <div className="card missing">
                  <p>
                    Rightco AI compares your profile with other people and suggests the best five.
                  </p>
                  <button className="primary" onClick={search} disabled={busy !== null}>
                    Search
                  </button>
                </div>
              )}
            </ReadyProfile>
            {(!isFirst || busy === 'search') && (
              <SuggestionList
                suggestions={suggestions}
                searching={busy === 'search'}
              >
                {profile.profile?.confirmed && !isFirst && (
                  <button className="primary" onClick={search} disabled={busy !== null}>
                    Search again
                  </button>
                )}
              </SuggestionList>
            )}
          </>
        )
      }}
    </CofoundersPage>
  )
}
