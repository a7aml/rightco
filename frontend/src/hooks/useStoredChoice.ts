import { useState } from 'react'

/** A choice about the layout, remembered in this browser. Null until the user makes one. */
export function useStoredChoice(key: string) {
  const [choice, setChoice] = useState(() => localStorage.getItem(key))

  function choose(next: string) {
    localStorage.setItem(key, next)
    setChoice(next)
  }

  return [choice, choose] as const
}
