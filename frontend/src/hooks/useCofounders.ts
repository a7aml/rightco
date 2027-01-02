import { useCallback, useEffect, useRef, useState } from 'react'
import * as api from '../api/cofounders'
import type { Cofounders, RequestAction } from '../api/cofounders'
import { messageOf } from '../errors'
import type { Page } from './useView'

/**
 * The user's suggestions and connections, and every action that changes them. It loads when a
 * page that shows them opens. A running search survives moving between pages, because it is paid.
 */
export function useCofounders(page: Page, isDemo: boolean) {
  const [data, setData] = useState<Cofounders | null>(null)
  const [busy, setBusy] = useState<'search' | 'save' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const isRunning = useRef(false)
  const latest = useRef(0)
  // The demo shows on every page how far the visitor is.
  const isShown =
    isDemo || page === 'find' || page === 'connections' || page === 'help'

  const settle = useCallback(async (action: () => Promise<Cofounders>) => {
    // An action can overtake a reload, whose older answer must then be ignored.
    const turn = ++latest.current
    const isLatest = () => turn === latest.current
    isRunning.current = true
    try {
      const next = await action()
      if (!isLatest()) return
      setData(next)
      setError(null)
    } catch (failure) {
      if (isLatest()) setError(messageOf(failure))
    } finally {
      if (isLatest()) {
        isRunning.current = false
        setBusy(null)
      }
    }
  }, [])

  useEffect(() => {
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    if (isShown && !isRunning.current) void settle(api.getCofounders)
  }, [isShown, page, settle])

  async function run(kind: 'search' | 'save' | null, action: () => Promise<Cofounders>) {
    setBusy(kind)
    setError(null)
    await settle(action)
  }

  const save = (change: () => Promise<void>) =>
    run('save', async () => {
      await change()
      return api.getCofounders()
    })

  const connect = (personId: string) =>
    run('save', async () => {
      await api.connect(personId)
      const next = await api.getCofounders()
      const sent = next.connections.find((connection) => connection.person.id === personId)
      if (!sent?.answers_itself) return next
      // Shows the sent request while the Sample person answers, which can take a minute.
      setData(next)
      await api.answerForSample(sent.id)
      return api.getCofounders()
    })

  return {
    data,
    busy,
    error,
    reload: () => run(null, api.getCofounders),
    search: () => run('search', api.searchCofounders),
    connect,
    answerForSample: (id: string) => save(() => api.answerForSample(id)),
    act: (id: string, action: RequestAction) => save(() => api.actOnRequest(id, action)),
  }
}

export type CofoundersState = ReturnType<typeof useCofounders>
