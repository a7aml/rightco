import { useCallback, useSyncExternalStore } from 'react'

/** Wide enough for the sidebar. Narrower screens get a menu that slides in. */
export const TABLET = '(min-width: 40rem)'
/** Wide enough for the full sidebar, the chat and the side panel together. */
export const WIDE = '(min-width: 72rem)'

export function useMedia(query: string) {
  const subscribe = useCallback(
    (onChange: () => void) => {
      const list = matchMedia(query)
      list.addEventListener('change', onChange)
      return () => list.removeEventListener('change', onChange)
    },
    [query],
  )
  return useSyncExternalStore(subscribe, () => matchMedia(query).matches)
}
