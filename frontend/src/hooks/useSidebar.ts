import { useState } from 'react'
import { WIDE, useMedia } from './useMedia'

const KEY = 'sidebar'

/** Small screens start with icons only, until the user chooses. The choice is remembered. */
export function useSidebar() {
  const isWide = useMedia(WIDE)
  const [choice, setChoice] = useState(() => localStorage.getItem(KEY))
  const collapsed = choice ? choice === 'collapsed' : !isWide

  function toggle() {
    const next = collapsed ? 'expanded' : 'collapsed'
    localStorage.setItem(KEY, next)
    setChoice(next)
  }

  return { collapsed, toggle }
}
