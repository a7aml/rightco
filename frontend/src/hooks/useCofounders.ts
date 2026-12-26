import { useCallback, useEffect, useState } from 'react'
import * as api from '../api/cofounders'
import type { Cofounders, RequestAction } from '../api/cofounders'
import { messageOf } from '../errors'

/** The user's suggestions and connections, and every action that changes them. */
export function useCofounders() {
  const [data, setData] = useState<Cofounders | null>(null)
  const [busy, setBusy] = useState<'load' | 'search' | 'save' | null>('load')
  const [error, setError] = useState<string | null>(null)

  const settle = useCallback(async (action: () => Promise<Cofounders>) => {
    try {
      setData(await action())
    } catch (failure) {
      setError(messageOf(failure))
    } finally {
      setBusy(null)
    }
  }, [])

  useEffect(() => {
    // State only changes after the request returns, which the linter cannot see.
    // oxlint-disable-next-line react/set-state-in-effect
    void settle(api.getCofounders)
  }, [settle])

  function run(kind: 'load' | 'search' | 'save', action: () => Promise<Cofounders>) {
    setBusy(kind)
    setError(null)
    return settle(action)
  }

  const save = (change: () => Promise<void>) =>
    run('save', async () => {
      await change()
      return api.getCofounders()
    })

  return {
    data,
    busy,
    error,
    reload: () => run('load', api.getCofounders),
    search: () => run('search', api.searchCofounders),
    connect: (personId: string) => save(() => api.connect(personId)),
    act: (id: string, action: RequestAction) => save(() => api.actOnRequest(id, action)),
  }
}

export type CofoundersState = ReturnType<typeof useCofounders>
