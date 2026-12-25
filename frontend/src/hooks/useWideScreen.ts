import { useSyncExternalStore } from 'react'

// Below this width the side panel opens from a button instead.
const WIDE = '(min-width: 56rem)'

function subscribe(onChange: () => void) {
  const query = matchMedia(WIDE)
  query.addEventListener('change', onChange)
  return () => query.removeEventListener('change', onChange)
}

export const useWideScreen = () => useSyncExternalStore(subscribe, () => matchMedia(WIDE).matches)
