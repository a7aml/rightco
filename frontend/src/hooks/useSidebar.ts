import { WIDE, useMedia } from './useMedia'
import { useStoredChoice } from './useStoredChoice'

/** Small screens start with icons only, until the user chooses. */
export function useSidebar() {
  const isWide = useMedia(WIDE)
  const [choice, choose] = useStoredChoice('sidebar')
  const collapsed = choice ? choice === 'collapsed' : !isWide
  return { collapsed, toggle: () => choose(collapsed ? 'expanded' : 'collapsed') }
}
